import io, json, re, sys
UI = "android/app/src/main/kotlin/io/github/omegadestroyer/pairfree/ui/"
QCY = "android/protocol/src/main/kotlin/io/github/omegadestroyer/pairfree/protocol/qcy/QcySession.kt"
RES = "android/app/src/main/res/"
def fail(m):
    print("HATA:", m); sys.exit(1)
def load(p):
    try:
        return open(p, encoding="utf-8").read()
    except FileNotFoundError:
        fail("dosya yok: " + p)
def once(t, old, new, label):
    n = t.count(old)
    if n != 1:
        fail(label + ": " + str(n) + " kez bulundu\n" + old[:120])
    return t.replace(old, new)
def drop_line(t, prefix, label):
    lines = t.split("\n")
    idx = [i for i, l in enumerate(lines) if l.strip().startswith(prefix)]
    if len(idx) != 1:
        fail(label + ": " + str(len(idx)) + " satir bulundu: " + prefix)
    del lines[idx[0]]
    return "\n".join(lines)
writes = {}
p = UI + "ConnectedScreen.kt"
t = load(p)
t = once(t, "        eq?.let { SoundCard(it, onOpenSound) }\n", "", "SES karti")
t = once(t, "for (tab in Tab.entries) {", "for (tab in Tab.entries.filter { it == Tab.HOME || it == Tab.SOUND }) {", "alt bar")
t = drop_line(t, "var hearingTest by rememberSaveable", "hearing state")
t = drop_line(t, "var finder by rememberSaveable", "finder state")
a = t.find("    val oneplusTest = remember")
b = t.find("    Column(Modifier.fillMaxSize()) {", a)
if a < 0 or b < 0:
    fail("hearing blok sinirlari bulunamadi")
t = t[:a] + t[b:]
t = drop_line(t, "onHearingTest = if", "hearing argumani")
t = drop_line(t, "onFinder = if", "finder argumani")
a = t.find("/**\n * The hearing test PairFree runs")
b = t.find("private const val HEARING_MIN_BANDS = 3", a)
if a < 0 or b < 0:
    fail("hearingTable sinirlari bulunamadi")
b = t.find("\n", b) + 1
t = t[:a] + t[b:]
t = drop_line(t, "Command.IN_EAR_DETECTION to R.string.in_ear_detection,", "in-ear satiri")
t = drop_line(t, "if (row.size == 1) Spacer", "spacer satiri")
writes[p] = t
print("ConnectedScreen OK")
p = UI + "SoundScreen.kt"
t = load(p)
old_params = """    /** Opens the brand's hearing test, where PairFree has one for the model. */
    onHearingTest: (() -> Unit)? = null,
    /** Opens the A/B sound finder (PairFree's own), for earbuds with a custom curve. */
    onFinder: (() -> Unit)? = null,
"""
t = once(t, old_params, "", "sound parametreleri")
t = drop_line(t, "if (onHearingTest != null) AppButton", "hearing dugmesi")
t = drop_line(t, "if (onFinder != null) AppButton", "finder dugmesi")
writes[p] = t
print("SoundScreen OK")
t = load(QCY)
old_sleep = """                    // QCY Audio's own name for item 10 is touchEnable (TouchBTNVM), which a model with buttons has no use for: the two apps disagree, so no row.
                    toggle(QcyItem.SLEEP_MODE, "sleep_mode").takeUnless { audioApp },
"""
new_sleep = """                    // QCY Audio's own name for item 10 is touchEnable (TouchBTNVM), which a model with buttons has no use for: the two apps disagree, so no row.
"""
t = once(t, old_sleep, new_sleep, "sleep DEVICE kaldir")
anchor = '            group("qcy_game", SettingTab.HOME, gameRows()),\n'
home_sleep = anchor + """            group(
                "other", SettingTab.HOME,
                listOfNotNull(
                    toggle(QcyItem.SLEEP_MODE, "sleep_mode").takeUnless { audioApp },
                ),
            ),
"""
t = once(t, anchor, home_sleep, "sleep HOME ekle")
writes[QCY] = t
print("QcySession OK")
p = "data/soundpeats/devices.json"
data = json.loads(load(p))
entries = data.get("devices") or data.get("models")
if not entries:
    fail("model listesi bulunamadi")
found = 0
for e in entries:
    if e.get("firmware_code") in ("QCYTS04", "SPTS04"):
        print(" ", e["firmware_code"], "user_range_db:", e["eq"]["user_range_db"], "-> 12")
        e["eq"]["user_range_db"] = 12
        found += 1
if found != 2:
    fail("kodlar bulunamadi: " + str(found))
buf = io.StringIO()
json.dump(data, buf, indent=2, ensure_ascii=False)
writes[p] = buf.getvalue() + "\n"
print("devices.json OK")
NAMES = {
    "vendor_classic": "Normal",
    "preset_name_bass_boost": "Bass +",
    "vendor_bass_reduction": "Bass -",
    "preset_name_electronic": "Elektronik",
    "vendor_popular": "Pop",
    "vendor_classical_music": "Klasik",
    "vendor_rock_and_roll": "Rock",
    "vendor_folk": "Halk",
    "vendor_treble_enhancement": "Tiz +",
}
for p in (RES + "values/strings.xml", RES + "values-tr/strings.xml"):
    t = load(p)
    for key, val in NAMES.items():
        t2, n = re.subn(r'(<string name="' + key + r'">)[^<]*(</string>)', r"\g<1>" + val + r"\g<2>", t)
        if n != 1:
            fail(p + " icinde " + key + ": " + str(n))
        t = t2
    writes[p] = t
    print(p + " OK")
for path, content in writes.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
print("\nTAMAM: 7 maddenin hepsi uygulandi.")
