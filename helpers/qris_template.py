
# Minimal QRIS template helper:
# Di proyek referensi, QRIS dibangkitkan dari kode statis + amount embed.
# Di sini kita cukup pakai kode statis dari config provider OR langsung pakai QR dari provider.
def build_qris_code(static_qris: str) -> str:
    # anggap static_qris sudah valid, kembalikan apa adanya
    return static_qris
