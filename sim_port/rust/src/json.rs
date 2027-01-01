// Minimal JSON reader (no external crates: nothing to download).
use std::collections::{BTreeMap, HashMap};

#[derive(Debug, Clone)]
pub enum Json { Null, Bool(bool), Num(f64), Str(String), Arr(Vec<Json>), Obj(Vec<(String, Json)>), /// a list or object that copies share (`share`); reads like the thing itself
    Shared(std::sync::Arc<Json>) }

impl Json {
    /// the value itself, also behind `Shared`: what to match on
    #[inline] pub fn own(&self) -> &Json { let mut j = self; while let Json::Shared(x) = j { j = x; } j }
    /// The same value with every list and object in it, down to `depth` levels, shared by its copies. The value itself stays as it is.
    pub fn share(self, depth: u32) -> Json {
        let wrap = |x: Json| match x { Json::Arr(_) | Json::Obj(_) => Json::Shared(std::sync::Arc::new(x.share(depth - 1))), x => x };
        match self {
            _ if depth == 0 => self,
            Json::Arr(v) => Json::Arr(v.into_iter().map(wrap).collect()),
            Json::Obj(v) => Json::Obj(v.into_iter().map(|(k, x)| (k, wrap(x))).collect()),
            x => x,
        }
    }
    pub fn get(&self, k: &str) -> &Json {
        if let Json::Obj(v) = self.own() { for (a, b) in v { if a == k { return b; } } }
        &Json::Null
    }
    pub fn has(&self, k: &str) -> bool { if let Json::Obj(v) = self.own() { v.iter().any(|(a, _)| a == k) } else { false } }
    pub fn f(&self) -> f64 { match self { Json::Num(n) => *n, Json::Bool(b) => *b as i32 as f64, _ => 0.0 } }
    pub fn i(&self) -> i32 { self.f() as i32 }
    pub fn b(&self) -> bool { match self { Json::Bool(b) => *b, Json::Num(n) => *n != 0.0, _ => false } }
    pub fn s(&self) -> &str { if let Json::Str(s) = self { s } else { "" } }
    pub fn arr(&self) -> &[Json] { if let Json::Arr(v) = self.own() { v } else { &[] } }
    pub fn obj(&self) -> &[(String, Json)] { if let Json::Obj(v) = self.own() { v } else { &[] } }
    pub fn is_null(&self) -> bool { matches!(self, Json::Null) }
    pub fn pair(&self) -> (i32, i32) { let a = self.arr(); (a[0].i(), a[1].i()) }
    pub fn pairs(&self) -> Vec<(i32, i32)> { self.arr().iter().map(|p| p.pair()).collect() }
    pub fn fmap(&self) -> HashMap<String, f64> { self.obj().iter().map(|(k, v)| (k.clone(), v.f())).collect() }
    pub fn bmap(&self) -> BTreeMap<String, f64> { self.obj().iter().map(|(k, v)| (k.clone(), v.f())).collect() }
}

pub fn parse(s: &str) -> Json {
    let b = s.as_bytes(); let mut i = 0;
    let v = val(b, &mut i); v
}
fn ws(b: &[u8], i: &mut usize) { while *i < b.len() && (b[*i] as char).is_ascii_whitespace() { *i += 1; } }
fn val(b: &[u8], i: &mut usize) -> Json {
    ws(b, i);
    match b[*i] {
        b'{' => { *i += 1; let mut v = Vec::new(); ws(b, i);
            if b[*i] == b'}' { *i += 1; return Json::Obj(v); }
            loop { ws(b, i); let k = string(b, i); ws(b, i); *i += 1; let x = val(b, i); v.push((k, x)); ws(b, i);
                if b[*i] == b',' { *i += 1; } else { *i += 1; break; } }
            Json::Obj(v) }
        b'[' => { *i += 1; let mut v = Vec::new(); ws(b, i);
            if b[*i] == b']' { *i += 1; return Json::Arr(v); }
            loop { v.push(val(b, i)); ws(b, i); if b[*i] == b',' { *i += 1; } else { *i += 1; break; } }
            Json::Arr(v) }
        b'"' => Json::Str(string(b, i)),
        b't' => { *i += 4; Json::Bool(true) }
        b'f' => { *i += 5; Json::Bool(false) }
        b'n' => { *i += 4; Json::Null }
        _ => { let st = *i; while *i < b.len() && matches!(b[*i], b'-' | b'+' | b'.' | b'e' | b'E' | b'0'..=b'9') { *i += 1; }
            Json::Num(std::str::from_utf8(&b[st..*i]).unwrap().parse().unwrap()) }
    }
}
fn string(b: &[u8], i: &mut usize) -> String {
    *i += 1; let mut out = Vec::new();
    while b[*i] != b'"' {
        if b[*i] == b'\\' { *i += 1; match b[*i] { b'n' => out.push(b'\n'), b't' => out.push(b'\t'), b'r' => out.push(b'\r'), b'b' => out.push(8), b'f' => out.push(12), b'u' => { let mut buf = [0u8; 4]; out.extend_from_slice(unicode(b, i).encode_utf8(&mut buf).as_bytes()); } c => out.push(c) } }
        else { out.push(b[*i]); }
        *i += 1;
    }
    *i += 1; String::from_utf8(out).unwrap()
}
/// The character of a \u escape, `i` on the 'u'; a surrogate pair is two escapes, a lone half becomes U+FFFD.
/// Leaves `i` on the last hex digit used.
fn unicode(b: &[u8], i: &mut usize) -> char {
    let hex = |at: usize| b.get(at..at + 4).and_then(|h| std::str::from_utf8(h).ok()).and_then(|h| u32::from_str_radix(h, 16).ok());
    let mut n = hex(*i + 1).unwrap();
    *i += 4;
    if (0xD800..0xDC00).contains(&n) && b.get(*i + 1..*i + 3) == Some(b"\\u") {
        if let Some(low) = hex(*i + 3).filter(|l| (0xDC00..0xE000).contains(l)) {
            n = 0x10000 + ((n - 0xD800) << 10) + (low - 0xDC00);
            *i += 6;
        }
    }
    char::from_u32(n).unwrap_or('\u{FFFD}')
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn string_escapes() {
        let s = |x: &str| parse(x).s().to_string();
        assert_eq!(s(r#""a\r\n\t\b\f\"\\\/z""#), "a\r\n\t\u{8}\u{c}\"\\/z");
        assert_eq!(s(r#""\u00e9\u4e2d""#), "\u{e9}\u{4e2d}");
        assert_eq!(s(r#""\ud83d\ude00!""#), "\u{1f600}!");
        assert_eq!(s(r#""\ud83dx \ude00 \ud83d\u0041""#), "\u{fffd}x \u{fffd} \u{fffd}A");
    }
}
