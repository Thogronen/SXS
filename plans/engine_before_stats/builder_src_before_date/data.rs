//! Reading the data root: the Luban tables (with the column typing scripts\build_db.py applies), CSV files,
//! level_props.csv curves and the msgpack region cells.
use crate::val::{parse, Val, NULL};
use std::cell::RefCell;
use std::collections::{BTreeMap, HashMap, HashSet};
use std::path::PathBuf;
use std::rc::Rc;

pub struct Table {
    pub rows: Vec<Val>,
    index: RefCell<HashMap<String, Rc<HashMap<String, Vec<usize>>>>>,
}

impl Table {
    /// Rows where `col` equals `key`, in file order.
    pub fn by(&self, col: &str, key: &Val) -> Vec<&Val> {
        let ix = {
            let mut cache = self.index.borrow_mut();
            cache
                .entry(col.to_string())
                .or_insert_with(|| {
                    let mut m: HashMap<String, Vec<usize>> = HashMap::new();
                    for (n, r) in self.rows.iter().enumerate() {
                        let v = r.get(col);
                        if !v.is_null() {
                            m.entry(v.key()).or_default().push(n);
                        }
                    }
                    Rc::new(m)
                })
                .clone()
        };
        ix.get(&key.key()).map(|v| v.iter().map(|&n| &self.rows[n]).collect()).unwrap_or_default()
    }
    pub fn first(&self, col: &str, key: &Val) -> Option<&Val> {
        self.by(col, key).first().copied()
    }
    /// The first row, or a panic naming what was looked for (the Python `[0]` on an empty result).
    pub fn one(&self, col: &str, key: impl Into<Val>) -> &Val {
        let key = key.into();
        self.first(col, &key).unwrap_or_else(|| panic!("no row with {col} = {key:?}"))
    }
}

pub struct Data {
    pub root: PathBuf,
    tables: RefCell<HashMap<String, Rc<Table>>>,
}

impl Data {
    pub fn new(root: PathBuf) -> Data {
        Data { root, tables: RefCell::new(HashMap::new()) }
    }
    pub fn path(&self, rel: &str) -> PathBuf {
        self.root.join(rel)
    }
    pub fn text(&self, rel: &str) -> String {
        let p = self.path(rel);
        std::fs::read_to_string(&p).unwrap_or_else(|e| panic!("cannot read {}: {e}", p.display()))
    }
    pub fn json(&self, rel: &str) -> Val {
        parse(&self.text(rel))
    }
    pub fn t(&self, name: &str) -> Rc<Table> {
        if let Some(t) = self.tables.borrow().get(name) {
            return t.clone();
        }
        let rows = match self.json(&format!("data/json/{name}.json")) {
            Val::Arr(a) => a,
            _ => panic!("{name}.json is not a list"),
        };
        let t = Rc::new(Table { rows: typed(rows), index: RefCell::new(HashMap::new()) });
        self.tables.borrow_mut().insert(name.to_string(), t.clone());
        t
    }
    /// CSV rows as objects of strings (csv.DictReader).
    pub fn csv(&self, rel: &str) -> Vec<Val> {
        let rows = csv(&self.text(rel));
        let Some((head, body)) = rows.split_first() else { return Vec::new() };
        body.iter()
            .filter(|r| !(r.len() == 1 && r[0].is_empty()))
            .map(|r| {
                Val::Obj(head.iter().enumerate().map(|(n, h)| (h.clone(), r.get(n).map(|s| Val::Str(s.clone())).unwrap_or(Val::Null))).collect())
            })
            .collect()
    }
}

/// The value each cell has after a round trip through data\sxs.db: bool -> int, an int in a REAL column -> float,
/// a number in a TEXT column -> text. Nested columns are left parsed (every reader json.loads them).
fn typed(mut rows: Vec<Val>) -> Vec<Val> {
    #[derive(Default, Clone, Copy)]
    struct Kind {
        nested: bool,
        real: bool,
        text: bool,
    }
    let mut kinds: HashMap<String, Kind> = HashMap::new();
    for r in &rows {
        for (k, v) in r.obj() {
            if !kinds.contains_key(k) {
                kinds.insert(k.clone(), Kind::default());
            }
            let e = kinds.get_mut(k).unwrap();
            match v {
                Val::Arr(_) | Val::Obj(_) => e.nested = true,
                Val::Float(_) => e.real = true,
                Val::Str(_) => e.text = true,
                _ => {}
            }
        }
    }
    for r in &mut rows {
        let Val::Obj(o) = r else { panic!("table row is not an object") };
        for (k, v) in o {
            let kd = kinds[k.as_str()];
            if kd.nested {
                continue;
            }
            let new = match v {
                Val::Bool(b) => Some(Val::Int(*b as i64)),
                _ => None,
            };
            if let Some(n) = new {
                *v = n;
            }
            match v {
                Val::Int(i) if kd.text => *v = Val::Str(i.to_string()),
                Val::Float(f) if kd.text => *v = Val::Str(format!("{f:?}")),
                Val::Int(i) if kd.real => *v = Val::Float(*i as f64),
                _ => {}
            }
        }
    }
    rows
}

/// RFC 4180 as Python's csv module reads it (quoted fields, doubled quotes, newlines inside quotes).
pub fn csv(text: &str) -> Vec<Vec<String>> {
    let text = text.strip_prefix('\u{feff}').unwrap_or(text);
    let (mut rows, mut row, mut field) = (Vec::new(), Vec::new(), String::new());
    let mut quoted = false;
    let mut it = text.chars().peekable();
    let mut any = false;
    while let Some(c) = it.next() {
        if quoted {
            if c == '"' {
                if it.peek() == Some(&'"') {
                    it.next();
                    field.push('"');
                } else {
                    quoted = false;
                }
            } else {
                // text mode: \r\n inside a field arrives as \n
                if c == '\r' && it.peek() == Some(&'\n') {
                    continue;
                }
                field.push(c);
            }
            continue;
        }
        match c {
            '"' if field.is_empty() => {
                quoted = true;
                any = true;
            }
            ',' => {
                row.push(std::mem::take(&mut field));
                any = true;
            }
            '\r' | '\n' => {
                if c == '\r' && it.peek() == Some(&'\n') {
                    it.next();
                }
                if any || !field.is_empty() {
                    row.push(std::mem::take(&mut field));
                }
                if !row.is_empty() {
                    rows.push(std::mem::take(&mut row));
                }
                any = false;
            }
            c => {
                field.push(c);
                any = true;
            }
        }
    }
    if any || !field.is_empty() {
        row.push(field);
        rows.push(row);
    }
    rows
}

/// data\level_props.csv: curve -> level -> [(prop, raw)] in file order.
pub struct Curves {
    pub map: HashMap<i64, BTreeMap<i64, Vec<(Rc<str>, i64)>>>,
}

impl Curves {
    pub fn load(d: &Data) -> Curves {
        let text = d.text("data/level_props.csv");
        let mut names: HashSet<Rc<str>> = HashSet::new();
        let mut map: HashMap<i64, BTreeMap<i64, Vec<(Rc<str>, i64)>>> = HashMap::new();
        for line in text.lines().skip(1) {
            let mut f = line.split(',');
            let cid: i64 = f.next().unwrap().parse().unwrap();
            let lv: i64 = f.next().unwrap().parse().unwrap();
            let prop = f.next().unwrap();
            let raw: i64 = f.next().unwrap().parse().unwrap();
            if !names.contains(prop) {
                names.insert(prop.into());
            }
            let prop = names.get(prop).unwrap().clone();
            let row = map.entry(cid).or_default().entry(lv).or_default();
            match row.iter_mut().find(|(p, _)| *p == prop) {
                Some(x) => x.1 = raw,
                None => row.push((prop, raw)),
            }
        }
        Curves { map }
    }
    pub fn row(&self, cid: i64, lv: i64) -> &[(Rc<str>, i64)] {
        self.map.get(&cid).and_then(|c| c.get(&lv)).map(|v| v.as_slice()).unwrap_or(&[])
    }
}

/// The subset of msgpack the unlock files use. Maps become arrays of [key, value] pairs.
pub fn msgpack(b: &[u8], i: &mut usize) -> Val {
    fn be(b: &[u8], i: &mut usize, n: usize) -> u64 {
        let mut v = 0u64;
        for _ in 0..n {
            v = v << 8 | b[*i] as u64;
            *i += 1;
        }
        v
    }
    fn arr(b: &[u8], i: &mut usize, n: u64) -> Val {
        Val::Arr((0..n).map(|_| msgpack(b, i)).collect())
    }
    fn map(b: &[u8], i: &mut usize, n: u64) -> Val {
        Val::Arr((0..n).map(|_| Val::Arr(vec![msgpack(b, i), msgpack(b, i)])).collect())
    }
    fn st(b: &[u8], i: &mut usize, n: u64) -> Val {
        let s = String::from_utf8_lossy(&b[*i..*i + n as usize]).into_owned();
        *i += n as usize;
        Val::Str(s)
    }
    let c = b[*i];
    *i += 1;
    match c {
        0x00..=0x7f => Val::Int(c as i64),
        0xe0..=0xff => Val::Int(c as i8 as i64),
        0x80..=0x8f => map(b, i, (c & 15) as u64),
        0x90..=0x9f => arr(b, i, (c & 15) as u64),
        0xa0..=0xbf => st(b, i, (c & 31) as u64),
        0xc0 => NULL.clone(),
        0xc2 => Val::Bool(false),
        0xc3 => Val::Bool(true),
        0xc4..=0xc6 => {
            let n = be(b, i, 1 << (c - 0xc4));
            st(b, i, n)
        }
        0xca => Val::Float(f32::from_bits(be(b, i, 4) as u32) as f64),
        0xcb => Val::Float(f64::from_bits(be(b, i, 8))),
        0xcc..=0xcf => Val::Int(be(b, i, 1 << (c - 0xcc)) as i64),
        0xd0 => Val::Int(be(b, i, 1) as u8 as i8 as i64),
        0xd1 => Val::Int(be(b, i, 2) as u16 as i16 as i64),
        0xd2 => Val::Int(be(b, i, 4) as u32 as i32 as i64),
        0xd3 => Val::Int(be(b, i, 8) as i64),
        0xd9..=0xdb => {
            let n = be(b, i, 1 << (c - 0xd9));
            st(b, i, n)
        }
        0xdc | 0xdd => {
            let n = be(b, i, if c == 0xdc { 2 } else { 4 });
            arr(b, i, n)
        }
        0xde | 0xdf => {
            let n = be(b, i, if c == 0xde { 2 } else { 4 });
            map(b, i, n)
        }
        _ => panic!("unsupported msgpack byte {c:#x}"),
    }
}
