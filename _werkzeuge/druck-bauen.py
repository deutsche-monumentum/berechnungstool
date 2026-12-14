"""Baut druck/index.html aus dem ausfuehrlichen Tool im internen Bereich.
Aufruf (im Repo-Ordner): python3 _werkzeuge/druck-bauen.py
Nach jeder Aenderung am ausfuehrlichen Tool erneut ausfuehren."""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
s = (root / 'intern/index.html').read_text(encoding='utf-8')
a = s.index('var IB_TOOL_HTML = '); e = s.index('\n', a)
tool = json.loads(s[a + len('var IB_TOOL_HTML = '):e].strip().rstrip(';'))

API = 'https://lptsdiubfsapzoyyiqda.supabase.co/functions/v1/musterberechnung'

# 1. Daten kommen ueber den Druck-Auftrag statt ueber die Anmeldung
alt = "  async function laden(){\n"
assert tool.count(alt) == 1
tool = tool.replace(alt, alt + """    if(window.IB_DRUCK){                       /* Druckseite: Daten aus dem Auftrag */
      var dd = await window.IB_DRUCK;
      if(!dd || dd.fehler) throw new Error(dd && dd.fehler || 'Auftrag nicht gefunden');
      IB_EINST = dd.einstellungen;
      dd.steuertabellen.forEach(function(t){ if(!Object.keys(IB_STEUER[t.art]).length) IB_STEUER[t.art] = t.daten; });
      IB_PROJEKTE = dd.projekte.map(function(p){
        return { id: p.id, name: p.deckname, land: p.bundesland, art: p.art,
                 einheiten: dd.einheiten.filter(function(e){ return e.projekt_id === p.id; })
                                        .sort(function(x, y){ return sortiere.compare(x.nummer, y.nummer); }) };
      });
      return true;
    }
""")

kopf = """<script>
/* Druckseite fuer die automatische Musterberechnung (wird von PDFShift geoeffnet) */
window.IB_DRUCK_API = '%s';
window.IB_DRUCK_TOKEN = new URLSearchParams(location.search).get('t') || '';
window.IB_DRUCK = fetch(window.IB_DRUCK_API + '?druck=' + encodeURIComponent(window.IB_DRUCK_TOKEN))
  .then(function(r){ return r.json(); }).catch(function(){ return null; });
window.ibDruckFertig = function(){ return !!window.IB_DRUCK_OK; };
</script>
""" % API

fuss = r"""<script>
(async function(){
  function fehler(t){ document.title = 'FEHLER: ' + t; if(window.console) console.error(t); }
  var d = await window.IB_DRUCK;
  if(!d || d.fehler){ fehler(d && d.fehler || 'keine Daten'); return; }
  if(!window.ibDatenBereit){ fehler('Tool nicht geladen'); return; }
  await window.ibDatenBereit;
  var A = d.auftrag, P = d.projekte[0];
  var zaehl = window.IB_ZAEHLDAUER; window.IB_ZAEHLDAUER = 0;
  try {
    var ps = document.getElementById('ib-projekt'), es = document.getElementById('ib-einheit');
    ps.value = P.deckname; ps.dispatchEvent(new Event('change', { bubbles: true }));
    es.value = A.wohnung;  es.dispatchEvent(new Event('change', { bubbles: true }));
    if(es.value !== A.wohnung) throw new Error('Wohnung ' + A.wohnung + ' nicht gefunden');
    if(window.ibBerechnen) window.ibBerechnen();
    var s = window.ibSammeln(), f = s.felder, w = s.auswahl;
    var euro = function(n){ return Math.round(n).toLocaleString('de-DE') + ' €'; };
    f['ib-name'] = [A.anrede, A.titel, A.vorname, A.nachname].filter(Boolean).join(' ');
    f['ib-zve-1-4'] = euro(A.zve); if('ib-zve-ab' in f) f['ib-zve-ab'] = euro(A.zve);
    w['ib-splitting'] = A.verheiratet ? 'Ja' : 'Nein';
    var kc = A.kirche ? (A.kist_land || '') : '';
    w['ib-kirchensteuer-label'] = kc;
    s.texte = s.texte || {};
    s.texte['ib-kirchensteuer-satz'] = (window.ibKistSatz ? window.ibKistSatz(kc) : 0).toLocaleString('de-DE', { minimumFractionDigits: 1 }) + ' %';
    s.ekFrei = false;
    window.ibEinsetzen(s);
    if(window.ibBezeichnungNachziehen) window.ibBezeichnungNachziehen(false);
    if(window.ibBerechnen) window.ibBerechnen();
  } catch(e){ window.IB_ZAEHLDAUER = zaehl; fehler(e.message); return; }
  window.IB_ZAEHLDAUER = zaehl;
  /* Kennzahlen fuer Mail und Kundenakte */
  var txt = function(id){ var e = document.getElementById(id); return e ? e.textContent.trim() : null; };
  var ergebnis = { objekt: P.deckname,
    kaufpreis: txt('ib-kaufpreis-einheit'), kaufpreis_nk: txt('ib-kaufpreis-inkl-nk'), eigenkapital: txt('ib-eigenkapital'),
    steuerersparnis_j1: (document.querySelector('#ib-z13 td.ib-t-v') || {}).textContent || null,
    ueberschuss_monat: txt('ib-l-ueberschuss'), netto_rendite: txt('ib-nettorendite') ? (document.querySelector('#ib-nettorendite .ib-fazit-wert') || {}).textContent : null,
    bezeichnung: (document.getElementById('ib-bezeichnung') || {}).value || null
  };
  try {
    var r = await fetch(window.IB_DRUCK_API + '?druck=' + encodeURIComponent(window.IB_DRUCK_TOKEN), {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ eingaben: window.ibSammeln(), ergebnis: ergebnis, objekt: P.deckname })
    });
    if(!r.ok) throw new Error('Speichern ' + r.status);
  } catch(e){ fehler(e.message); return; }
  document.body.classList.add('ib-druck-fertig');
  window.IB_DRUCK_OK = true;
})();
</script>
"""
i = tool.index('<title>')
tool = tool[:i] + kopf + tool[i:]
j = tool.rindex('</body>') if '</body>' in tool else len(tool)
tool = tool[:j] + fuss + tool[j:]
tool = tool.replace('<title>Berechnung ausführlich</title>', '<title>Musterberechnung</title>', 1)
(root / 'druck/index.html').write_text(tool, encoding='utf-8')
print('druck/index.html gebaut,', len(tool), 'Zeichen')
