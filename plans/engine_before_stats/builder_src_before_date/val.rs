//! JSON value with Python's number behaviour: ints stay ints, floats stay floats, objects keep insertion order.
//! `sim_port\rust\src\json.rs` is not reused: it reads every number as f64 and mangles some string escapes.
use std::collections::HashMap;
use std::fmt::Write;
use std::hash::Hash;

#[derive(Debug, Clone, PartialEq)]
pub enum Val {
    Null,
    Bool(bool),
    Int(i64),
    Float(f64),
    Str(String),
    Arr(Vec<Val>),
    Obj(Vec<(String, Val)>),
}

pub static NULL: Val = Val::Null;

impl Val {
    pub fn get(&self, k: &str) -> &Val {
        if let Val::Obj(v) = self {
            for (a, b) in v {
                if a == k {
                    return b;
                }
            }
        }
        &NULL
    }
    pub fn has(&self, k: &str) -> bool {
        matches!(self, Val::Obj(v) if v.iter().any(|(a, _)| a == k))
    }
    pub fn at(&self, i: usize) -> &Val {
        match self {
            Val::Arr(v) => v.get(i).unwrap_or(&NULL),
            _ => &NULL,
        }
    }
    pub fn arr(&self) -> &[Val] {
        match self {
            Val::Arr(v) => v,
            _ => &[],
        }
    }
    pub fn obj(&self) -> &[(String, Val)] {
        match self {
            Val::Obj(v) => v,
            _ => &[],
        }
    }
    pub fn values(&self) -> impl Iterator<Item = &Val> {
        self.obj().iter().map(|(_, v)| v)
    }
    pub fn f(&self) -> f64 {
        match self {
            Val::Int(i) => *i as f64,
            Val::Float(f) => *f,
            Val::Bool(b) => *b as i64 as f64,
            _ => 0.0,
        }
    }
    pub fn i(&self) -> i64 {
        match self {
            Val::Int(i) => *i,
            Val::Float(f) => *f as i64,
            Val::Bool(b) => *b as i64,
            Val::Str(s) => s.trim().parse().unwrap_or_else(|_| panic!("not an integer: {s:?}")),
            _ => 0,
        }
    }
    pub fn s(&self) -> &str {
        match self {
            Val::Str(s) => s,
            _ => "",
        }
    }
    pub fn is_null(&self) -> bool {
        matches!(self, Val::Null)
    }
    /// Python truthiness.
    pub fn truthy(&self) -> bool {
        match self {
            Val::Null => false,
            Val::Bool(b) => *b,
            Val::Int(i) => *i != 0,
            Val::Float(f) => *f != 0.0,
            Val::Str(s) => !s.is_empty(),
            Val::Arr(v) => !v.is_empty(),
            Val::Obj(v) => !v.is_empty(),
        }
    }
    /// Python str() of a scalar used as a dict key.
    pub fn key(&self) -> String {
        match self {
            Val::Str(s) => s.clone(),
            Val::Int(i) => i.to_string(),
            Val::Null => "None".into(),
            Val::Float(f) => format!("{f:?}"),
            _ => panic!("unhashable key {self:?}"),
        }
    }
    fn num(&self) -> Option<i64> {
        match self {
            Val::Int(i) => Some(*i),
            Val::Bool(b) => Some(*b as i64),
            _ => None,
        }
    }
    pub fn add(&self, o: &Val) -> Val {
        match (self.num(), o.num()) {
            (Some(a), Some(b)) => Val::Int(a + b),
            _ => Val::Float(self.f() + o.f()),
        }
    }
    pub fn mul(&self, o: &Val) -> Val {
        match (self.num(), o.num()) {
            (Some(a), Some(b)) => Val::Int(a * b),
            _ => Val::Float(self.f() * o.f()),
        }
    }
}

/// CPython 3.12+ sum(): exact while all ints, Neumaier-compensated once a float appears.
pub fn pysum<'a>(it: impl IntoIterator<Item = &'a Val>) -> Val {
    let mut int = 0i64;
    let mut float: Option<(f64, f64)> = None;
    for v in it {
        match (&mut float, v) {
            (None, Val::Int(i)) => int += i,
            (None, Val::Bool(b)) => int += *b as i64,
            (None, x) => {
                let mut acc = (int as f64, 0.0);
                neumaier(&mut acc, x.f());
                float = Some(acc);
            }
            (Some(acc), x) => neumaier(acc, x.f()),
        }
    }
    match float {
        None => Val::Int(int),
        Some(a) => Val::Float(finish(a)),
    }
}

pub fn fsum(it: impl IntoIterator<Item = f64>) -> f64 {
    let mut acc = (0.0, 0.0);
    for x in it {
        neumaier(&mut acc, x);
    }
    finish(acc)
}

fn neumaier(acc: &mut (f64, f64), x: f64) {
    let t = acc.0 + x;
    if acc.0.abs() >= x.abs() {
        acc.1 += (acc.0 - t) + x;
    } else {
        acc.1 += (x - t) + acc.0;
    }
    acc.0 = t;
}

fn finish(a: (f64, f64)) -> f64 {
    if a.1 != 0.0 && a.1.is_finite() {
        a.0 + a.1
    } else {
        a.0
    }
}

/// Insertion-ordered map (a Python dict).
#[derive(Clone)]
pub struct OMap<K, V> {
    pub keys: Vec<K>,
    pub vals: Vec<V>,
    ix: HashMap<K, usize>,
}

impl<K: Hash + Eq + Clone, V> OMap<K, V> {
    pub fn new() -> Self {
        OMap { keys: Vec::new(), vals: Vec::new(), ix: HashMap::new() }
    }
    pub fn entry(&mut self, k: K, default: impl FnOnce() -> V) -> &mut V {
        let i = match self.ix.get(&k) {
            Some(&i) => i,
            None => {
                self.ix.insert(k.clone(), self.vals.len());
                self.keys.push(k);
                self.vals.push(default());
                self.vals.len() - 1
            }
        };
        &mut self.vals[i]
    }
    pub fn set(&mut self, k: K, v: V) {
        match self.ix.get(&k) {
            Some(&i) => self.vals[i] = v,
            None => {
                self.entry(k, || v);
            }
        }
    }
    pub fn get(&self, k: &K) -> Option<&V> {
        self.ix.get(k).map(|&i| &self.vals[i])
    }
    pub fn has(&self, k: &K) -> bool {
        self.ix.contains_key(k)
    }
    pub fn iter(&self) -> impl Iterator<Item = (&K, &V)> {
        self.keys.iter().zip(self.vals.iter())
    }
    pub fn sorted(&self) -> Vec<(&K, &V)>
    where
        K: Ord,
    {
        let mut v: Vec<_> = self.iter().collect();
        v.sort_by(|a, b| a.0.cmp(b.0));
        v
    }
}

// ---------------------------------------------------------------- building
impl From<i64> for Val {
    fn from(v: i64) -> Val {
        Val::Int(v)
    }
}
impl From<usize> for Val {
    fn from(v: usize) -> Val {
        Val::Int(v as i64)
    }
}
impl From<f64> for Val {
    fn from(v: f64) -> Val {
        Val::Float(v)
    }
}
impl From<bool> for Val {
    fn from(v: bool) -> Val {
        Val::Bool(v)
    }
}
impl From<&str> for Val {
    fn from(v: &str) -> Val {
        Val::Str(v.into())
    }
}
impl From<String> for Val {
    fn from(v: String) -> Val {
        Val::Str(v)
    }
}
impl From<&Val> for Val {
    fn from(v: &Val) -> Val {
        v.clone()
    }
}
impl<T: Into<Val>> From<Vec<T>> for Val {
    fn from(v: Vec<T>) -> Val {
        Val::Arr(v.into_iter().map(Into::into).collect())
    }
}

#[macro_export]
macro_rules! obj {
    ($($k:expr => $v:expr),* $(,)?) => { $crate::val::Val::Obj(vec![$((String::from($k), $crate::val::Val::from($v))),*]) };
}
#[macro_export]
macro_rules! arr {
    ($($v:expr),* $(,)?) => { $crate::val::Val::Arr(vec![$($crate::val::Val::from($v)),*]) };
}

pub fn omap_obj<K: Hash + Eq + Clone + ToString, V: Clone + Into<Val>>(m: &OMap<K, V>) -> Val {
    Val::Obj(m.iter().map(|(k, v)| (k.to_string(), v.clone().into())).collect())
}

// ---------------------------------------------------------------- parse
pub fn parse(s: &str) -> Val {
    let b = s.strip_prefix('\u{feff}').unwrap_or(s).as_bytes();
    let mut i = 0;
    let v = value(b, &mut i);
    ws(b, &mut i);
    assert!(i == b.len(), "trailing data in JSON at byte {i}");
    v
}

fn ws(b: &[u8], i: &mut usize) {
    while *i < b.len() && matches!(b[*i], b' ' | b'\t' | b'\r' | b'\n') {
        *i += 1;
    }
}

fn value(b: &[u8], i: &mut usize) -> Val {
    ws(b, i);
    match b[*i] {
        b'{' => {
            *i += 1;
            let mut v: Vec<(String, Val)> = Vec::new();
            let mut seen: HashMap<String, usize> = HashMap::new();
            loop {
                ws(b, i);
                if b[*i] == b'}' {
                    *i += 1;
                    break;
                }
                let k = string(b, i);
                ws(b, i);
                *i += 1; // ':'
                let x = value(b, i);
                match seen.get(&k) {
                    Some(&n) => v[n].1 = x, // a repeated key: the last one wins, as in Python
                    None => {
                        seen.insert(k.clone(), v.len());
                        v.push((k, x));
                    }
                }
                ws(b, i);
                if b[*i] == b',' {
                    *i += 1;
                }
            }
            Val::Obj(v)
        }
        b'[' => {
            *i += 1;
            let mut v = Vec::new();
            loop {
                ws(b, i);
                if b[*i] == b']' {
                    *i += 1;
                    break;
                }
                v.push(value(b, i));
                ws(b, i);
                if b[*i] == b',' {
                    *i += 1;
                }
            }
            Val::Arr(v)
        }
        b'"' => Val::Str(string(b, i)),
        b't' => {
            *i += 4;
            Val::Bool(true)
        }
        b'f' => {
            *i += 5;
            Val::Bool(false)
        }
        b'n' => {
            *i += 4;
            Val::Null
        }
        b'N' => {
            *i += 3;
            Val::Float(f64::NAN)
        }
        b'I' => {
            *i += 8;
            Val::Float(f64::INFINITY)
        }
        b'-' if b[*i + 1] == b'I' => {
            *i += 9;
            Val::Float(f64::NEG_INFINITY)
        }
        _ => {
            let start = *i;
            while *i < b.len() && matches!(b[*i], b'-' | b'+' | b'.' | b'e' | b'E' | b'0'..=b'9') {
                *i += 1;
            }
            let t = std::str::from_utf8(&b[start..*i]).unwrap();
            if !t.contains(['.', 'e', 'E']) {
                if let Ok(n) = t.parse() {
                    return Val::Int(n);
                }
            }
            Val::Float(t.parse().unwrap_or_else(|_| panic!("bad number {t:?}")))
        }
    }
}

fn hex4(b: &[u8], at: usize) -> u32 {
    u32::from_str_radix(std::str::from_utf8(&b[at..at + 4]).unwrap(), 16).unwrap()
}

fn string(b: &[u8], i: &mut usize) -> String {
    *i += 1;
    let mut out = Vec::new();
    while b[*i] != b'"' {
        if b[*i] != b'\\' {
            out.push(b[*i]);
            *i += 1;
            continue;
        }
        *i += 1;
        match b[*i] {
            b'n' => out.push(b'\n'),
            b't' => out.push(b'\t'),
            b'r' => out.push(b'\r'),
            b'b' => out.push(8),
            b'f' => out.push(12),
            b'u' => {
                let mut c = hex4(b, *i + 1);
                *i += 4;
                if (0xd800..0xdc00).contains(&c) && b[*i + 1] == b'\\' && b[*i + 2] == b'u' {
                    let low = hex4(b, *i + 3);
                    c = 0x10000 + ((c - 0xd800) << 10) + (low - 0xdc00);
                    *i += 6;
                }
                let c = char::from_u32(c).unwrap_or('\u{fffd}');
                out.extend_from_slice(c.encode_utf8(&mut [0; 4]).as_bytes());
            }
            c => out.push(c),
        }
        *i += 1;
    }
    *i += 1;
    String::from_utf8(out).unwrap()
}

// ---------------------------------------------------------------- write
pub fn write(v: &Val, out: &mut String) {
    match v {
        Val::Null => out.push_str("null"),
        Val::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
        Val::Int(i) => {
            write!(out, "{i}").unwrap();
        }
        Val::Float(f) => {
            assert!(f.is_finite(), "non-finite number in output");
            write!(out, "{f:?}").unwrap();
        }
        Val::Str(s) => write_str(s, out),
        Val::Arr(a) => {
            out.push('[');
            for (n, x) in a.iter().enumerate() {
                if n > 0 {
                    out.push(',');
                }
                write(x, out);
            }
            out.push(']');
        }
        Val::Obj(o) => {
            out.push('{');
            for (n, (k, x)) in o.iter().enumerate() {
                if n > 0 {
                    out.push(',');
                }
                write_str(k, out);
                out.push(':');
                write(x, out);
            }
            out.push('}');
        }
    }
}

fn write_str(s: &str, out: &mut String) {
    out.push('"');
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 32 => write!(out, "\\u{:04x}", c as u32).unwrap(),
            c => out.push(c),
        }
    }
    out.push('"');
}
