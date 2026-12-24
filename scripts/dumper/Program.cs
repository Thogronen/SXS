using System.Reflection; using System.Text; using System.Text.RegularExpressions; using System.Collections;
using Luban;
AppDomain.CurrentDomain.AssemblyResolve += (s,e)=>{ var n=new AssemblyName(e.Name).Name; var p=Path.Combine(AppContext.BaseDirectory,n+".dll"); return File.Exists(p)?Assembly.LoadFrom(p):null; };
if (args.Length>3){ try{ var tt=typeof(Common.Tables).Assembly.GetType("Common."+args[3]); var inst=Activator.CreateInstance(tt,new ByteBuf(File.ReadAllBytes(Path.Combine(args[0],args[4])))); Console.WriteLine("ok"); }catch(Exception ex){ {var s=(ex.InnerException??ex).ToString(); Console.WriteLine(s.Substring(0,Math.Min(1800,s.Length)));} } return; } // DEBUGTYPE
var tablesDir = args[0]; var tablesSrc = args[1]; var outDir = args[2];
Directory.CreateDirectory(outDir);
var asm = typeof(Common.Tables).Assembly;
var map = new Dictionary<string,string>();
foreach (Match m in Regex.Matches(File.ReadAllText(tablesSrc), @"new (Tb\w+)\(loader\(""([^""]+)""\)\)")) map[m.Groups[1].Value] = m.Groups[2].Value;
int ok=0, fail=0, missing=0; var errs = new List<string>();
foreach (var kv in map) {
  var file = Path.Combine(tablesDir, Path.GetFileName(kv.Value) + ".g.bin");
  if (!File.Exists(file)) file = Path.Combine(tablesDir, Path.GetFileName(kv.Value) + ".bin");
  if (!File.Exists(file)) { missing++; continue; }
  try {
    var t = asm.GetType("Common." + kv.Key);
    var inst = Activator.CreateInstance(t, new ByteBuf(File.ReadAllBytes(file)));
    var dl = t.GetProperty("DataList"); object list = dl!=null ? dl.GetValue(inst) : new object[]{ t.GetProperty("Data").GetValue(inst) };
    var sb = new StringBuilder(); sb.Append('['); bool first=true;
    foreach (var row in (IEnumerable)list) { if(!first) sb.Append(','); first=false; Write(sb,row,0); }
    sb.Append(']'); File.WriteAllText(Path.Combine(outDir, kv.Key + ".json"), sb.ToString()); ok++;
  } catch (Exception e) { fail++; if (errs.Count<15) errs.Add(kv.Key+": "+(e.InnerException??e).GetType().Name+" "+(e.InnerException??e).Message); }
}
Console.WriteLine($"ok={ok} fail={fail} missing={missing}"); foreach (var e in errs) Console.WriteLine(e);

static void Write(StringBuilder sb, object o, int d) {
  if (o==null) { sb.Append("null"); return; }
  var t=o.GetType();
  if (d>8) { sb.Append("\"...\""); return; }
  if (o is string s) { sb.Append(System.Text.Json.JsonSerializer.Serialize(s)); return; }
  if (o is bool b) { sb.Append(b?"true":"false"); return; }
  if (t.IsEnum) { sb.Append('"').Append(o.ToString()).Append('"'); return; }
  if (t.IsPrimitive) { if (o is float f) sb.Append(double.IsFinite(f)? f.ToString("R",System.Globalization.CultureInfo.InvariantCulture):"null"); else if (o is double dd) sb.Append(double.IsFinite(dd)? dd.ToString("R",System.Globalization.CultureInfo.InvariantCulture):"null"); else sb.Append(Convert.ToString(o,System.Globalization.CultureInfo.InvariantCulture)); return; }
  if (o is IDictionary dict) { sb.Append('{'); bool fi=true; foreach (DictionaryEntry e in dict){ if(!fi) sb.Append(','); fi=false; sb.Append(System.Text.Json.JsonSerializer.Serialize(Convert.ToString(e.Key))).Append(':'); Write(sb,e.Value,d+1);} sb.Append('}'); return; }
  // the game's own map types are not IDictionary: any sequence of KeyValuePair is written as an object
  if (o is IEnumerable kvs && t.GetInterfaces().Any(i => i.IsGenericType && i.GetGenericTypeDefinition()==typeof(IEnumerable<>) && i.GetGenericArguments()[0].IsGenericType && i.GetGenericArguments()[0].GetGenericTypeDefinition()==typeof(KeyValuePair<,>))) {
    sb.Append('{'); bool fk=true;
    foreach (var e in kvs){ var et=e.GetType(); if(!fk) sb.Append(','); fk=false; sb.Append(System.Text.Json.JsonSerializer.Serialize(Convert.ToString(et.GetProperty("Key").GetValue(e)))).Append(':'); Write(sb,et.GetProperty("Value").GetValue(e),d+1);} sb.Append('}'); return; }
  if (o is IEnumerable en) { sb.Append('['); bool fi=true; foreach (var x in en){ if(!fi) sb.Append(','); fi=false; Write(sb,x,d+1);} sb.Append(']'); return; }
  sb.Append('{'); bool fs=true;
  foreach (var fld in t.GetFields(BindingFlags.Public|BindingFlags.Instance)) { if(!fs) sb.Append(','); fs=false; sb.Append('"').Append(fld.Name).Append("\":"); Write(sb,fld.GetValue(o),d+1); }
  sb.Append('}');
}






