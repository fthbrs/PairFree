import pathlib
p=pathlib.Path("android/app/src/main/kotlin/io/github/omegadestroyer/pairfree/ui/DeviceArtTable.kt")
s=p.read_text()
add='''internal val ART_BY_CODE: Map<String, DeviceArt> = mapOf(
    "QCYTS04" to DeviceArt(R.drawable.device_generic_bud, R.drawable.device_generic_case),
    "SPTS04" to DeviceArt(R.drawable.device_generic_bud, R.drawable.device_generic_case),
)

'''
marker="/** For models without drawings"
assert "ART_BY_CODE" not in s and marker in s
p.write_text(s.replace(marker, add+marker, 1))
print("ART_BY_CODE eklendi")
