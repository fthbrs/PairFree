import json,re,shutil,sys
from pathlib import Path
R=Path.cwd(); RES=R/"android/app/src/main/res"
K="android/app/src/main/kotlin/io/github/omegadestroyer/pairfree"
def die(m): print("HATA:",m); sys.exit(1)
def rd(p): return p.read_text(encoding="utf-8")
def wr(p,s): p.write_text(s,encoding="utf-8",newline="\n")
def sub(p,pat,repl,fl=0):
 s=rd(p); n=len(re.findall(pat,s,fl))
 if n!=1: die(str(p)+" desen yok: "+pat[:50])
 wr(p,re.sub(pat,repl,s,count=1,flags=fl))
def lines(p): return rd(p).split("\n")
def save(p,l): wr(p,"\n".join(l))
def find(l,needle,p):
 for i,x in enumerate(l):
  if needle in x: return i
 die(str(p)+" bulunamadi: "+needle)
def del_until(l,i,pred,p):
 for j in range(i+1,len(l)):
  if pred(l[j]): return l[:i]+l[j+1:],j-i+1
 die(str(p)+" blok sonu yok")
def del_match(l,needle,p,minimum=1):
 o=[x for x in l if needle not in x]
 if len(l)-len(o)<minimum: die(str(p)+" satir yok: "+needle)
 return o,len(l)-len(o)
def del_priv(l,p):
 i=find(l,"R.string.privacy_line",p)
 return del_until(l,i-1,lambda x:x.strip()==")",p)
if not (R/"android/app/build.gradle.kts").exists(): die("Repo kokunde degilsin.")
for d in sorted(RES.glob("values-*")):
 if d.is_dir() and d.name!="values-tr": shutil.rmtree(d)
print("diller tamam")
pj=R/"data/soundpeats/devices.json"; data=json.loads(rd(pj))
data["devices"]=[d for d in data["devices"] if d.get("firmware_code") in ("QCYTS04","SPTS04")]
pj.write_text(json.dumps(data,ensure_ascii=False,indent=1)+"\n",encoding="utf-8")
print("modeller:",[d["firmware_code"] for d in data["devices"]])
core=R/"android/core/src/main/kotlin/io/github/omegadestroyer/pairfree"
sub(core/"brands/BrandDriver.kt",r"listOf\(\s*SoundpeatsSpec,.*?TozoSpec,?\s*\)","listOf(\n            SoundpeatsSpec, QcySpec,\n        )",re.S)
sub(core/"brands/Qcy.kt",r"override fun paired\(address: String, name: String, uuids: List<String>\): Paired =\s*Paired\(address, name, Brand\.QCY, model = QcyModels\.fromName\(name\)\.singleOrNull\(\)\?\.code\)",'override fun paired(address: String, name: String, uuids: List<String>): Paired? =\n        if (name.contains("capsule3", ignoreCase = true)) Paired(address, name, Brand.QCY, model = QcyModels.fromName(name).singleOrNull()?.code) else null')
print("marka tamam")
t=R/K/"ui/DeviceArtTable.kt"; ls=rd(t).splitlines()
pre=next(i for i,x in enumerate(ls) if x.rstrip().endswith("mapOf("))
cap=next(x for x in ls if '"soundpeats capsule3 pro" to DeviceArt(' in x)
tail=next(i for i,x in enumerate(ls) if "For models without drawings" in x)
wr(t,"\n".join(ls[:pre+1]+[cap,")",""]+ls[tail:])+"\n")
ap=R/K/"ui/PairFreeApp.kt"; s=rd(ap)
if "R.drawable.device_h3_case" not in s: die("h3 yok")
wr(ap,s.replace("R.drawable.device_h3_case","R.drawable.device_generic_case"))
keep={"device_generic_bud.xml","device_generic_case.xml","device_generic_headphones_bud.xml","device_generic_speaker_bud.xml"}
n=0
for f in RES.glob("drawable*/device_*.xml"):
 if f.name not in keep: f.unlink(); n+=1
print("drawable silindi:",n)
g=R/"android/app/build.gradle.kts"
sub(g,r'applicationId = "io\.github\.omegadestroyer\.pairfree"','applicationId = "io.github.omegadestroyer.pairfree.capsule3pro"')
sub(g,r"versionCode = 31000","versionCode = 31001")
ci=R/".github/workflows/ci.yml"
if ci.exists(): ci.unlink()
wf=R/".github/workflows/build-slim.yml"; wf.parent.mkdir(parents=True,exist_ok=True)
wf.write_text('''name: Build Slim APK
on:
  push:
    branches: [main]
  workflow_dispatch:
permissions:
  contents: read
jobs:
  build:
    runs-on: ubuntu-latest
    timeout-minutes: 45
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: "25"
      - name: Accept Android SDK licences
        run: |
          sdkmanager_path="$(find "${ANDROID_HOME:-/usr/local/lib/android/sdk}/cmdline-tools" -name sdkmanager -type f | sort | tail -n 1)"
          yes | "$sdkmanager_path" --licenses > /dev/null
      - name: Build debug APK
        working-directory: android
        run: ./gradlew :app:assembleDebug --no-configuration-cache --stacktrace
      - uses: actions/upload-artifact@v4
        with:
          name: pairfree-capsule3pro-slim-apk
          path: android/app/build/outputs/apk/debug/app-debug.apk
''',encoding="utf-8")
print("gradle+workflow tamam")
p=R/K/"ui/PairFreeApp.kt"; ls=lines(p)
i=find(ls,"failure(status)?.let",p); ls,_=del_until(ls,i,lambda x:x=="        }",p)
for needle in ("R.string.connect_title","R.string.connect_hint","R.string.permission_title","R.string.permission_body","MissingDevice(vm)","LanguageButton(Modifier.fillMaxWidth())","LookButton(Modifier.fillMaxWidth())"):
 ls,_=del_match(ls,needle,p)
ls,_=del_priv(ls,p); save(p,ls); print("PairFreeApp tamam")
p=R/K/"ui/DeviceScreen.kt"; ls=lines(p)
i=find(ls,"state.firmware?.let",p); ls,_=del_until(ls,i,lambda x:x=="            }",p)
li=find(ls,"R.string.maintenance",p)
if ls[li-1].strip()!="Panel {": die("maintenance paneli yeri garip")
ls,_=del_until(ls,li-1,lambda x:x=="        }",p)
i=find(ls,"if (choosingReport)",p); ls,_=del_until(ls,i,lambda x:x=="    }",p)
ls,_=del_priv(ls,p); save(p,ls); print("DeviceScreen tamam")
p=R/K/"ui/ConnectedScreen.kt"; ls=lines(p)
ls,_=del_match(ls,"val firmware = state.firmware?.let { stringResource(R.string.firmware",p)
for i,x in enumerate(ls):
 if "Label(listOfNotNull(link, firmware)" in x:
  ind=x[:len(x)-len(x.lstrip())]
  ls[i]=ind+"Label(link, color = if (live) Look.colors.label else Look.colors.accent)"
  break
else: die("ConnectedScreen Label yok")
save(p,ls); print("ConnectedScreen tamam")
p=R/K/"AppViewModel.kt"; ls=lines(p)
i=find(ls,"if (prompt && !statusSettings.asked",p); ls,_=del_until(ls,i,lambda x:x=="        }",p)
hits=0
for i,x in enumerate(ls):
 if x.strip()=="fun onStop() = hub.screens(visible = false)":
  ind=x[:len(x)-len(x.lstrip())]
  ls[i]=ind+"fun onStop() { /* SLIM: keep channel open in background. */ }"; hits+=1
if hits!=1: die("onStop tek degil")
save(p,ls); print("AppViewModel tamam")
for loc in ("values","values-tr"):
 sp=RES/loc/"strings.xml"
 if sp.exists():
  ls=lines(sp); ls,n=del_match(ls,'name="desktop_update_',sp,minimum=1 if loc=="values" else 0); save(sp,ls)
