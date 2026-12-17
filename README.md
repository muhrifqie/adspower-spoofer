# 🕵️ AdsPower Device Spoofer

> Spoof semua sinyal device detection AdsPower (MAC, UUID, hostname, model, dll) yang dikirim ke server — **satu Enter** untuk spoof langsung. Pure stdlib, no dependency, auto-detect instalasi.

![platform](https://img.shields.io/badge/platform-Windows-blue)
![python](https://img.shields.io/badge/python-3.8%2B-green)
![deps](https://img.shields.io/badge/dependencies-none%20(stdlib)-brightgreen)
![license](https://img.shields.io/badge/license-MIT-lightgrey)

## ⚠️ Disclaimer

Untuk riset & edukasi tentang device fingerprinting. Gunakan hanya pada mesin milik sendiri sesuai ToS AdsPower. Risiko ditanggung pengguna.

## 🚀 Cara pakai

```bash
cd C:\BOT\Adspower\spoof
python main.py
```

Script akan:
1. **Cek & install requirements** otomatis (jika belum ada)
2. **Detect AdsPower** — registry, proses, directory scan (3 lapisan)
3. Tampilkan info instalasi
4. **Tunggu Enter** — tekan Enter untuk mulai spoof
5. Generate device identity random baru
6. Hentikan AdsPower (jika berjalan)
7. Patch file runtime `main.min.js` (26 titik)
8. Jalankan AdsPower kembali
9. **Verifikasi** spoof via local API (6 sinyal cross-check)
10. Tampilkan instruksi selanjutnya

## 🔄 Alur interaktif

```
  AdsPower Device Spoofer

  ▶ Memeriksa Dependensi          ← auto-install kalau perlu
  ✓ Dependensi terpasang.

  ▶ Mendeteksi Instalasi AdsPower  ← auto-detect path
  ▶ Info Instalasi
         Terpasang  YA
            Varian  global
             Exe  C:\Program Files\AdsPower Global\AdsPower Global.exe
       Runtime siap  YA
            Backup  ADA

  ▶ Siap Spoof
  Script akan:
    1. Generate device identity baru (random)
    2. Hentikan AdsPower (jika berjalan)
    3. Patch file runtime main.min.js
    4. Jalankan AdsPower kembali
    5. Verifikasi spoof via local API

  ▶ Tekan Enter untuk mulai spoof... [Enter]    ← KONFIRMASI

  ▶ Identity Baru
               MAC  42:7e:26:3d:99:1b
          Hostname  DESKTOP-PAMXE3C
           OS UUID  ac153a15-a9a9-419e-aa02-a9d126ecdca9
     Hardware UUID  4ce0f1ca-6cd5-407d-8e4e-34a638f83e2e
      Manufacturer  Acer
             Model  Swift X

  ✓ Patch diterapkan: 26/26
  ✓ AdsPower siap (port 20725).

  ▶ Cek Identitas
  ✓ OK  MAC          live= 42:7e:26:3d:99:1b     expected= 42:7e:26:3d:99:1b
  ✓ OK  Hostname     live= DESKTOP-PAMXE3C       expected= DESKTOP-PAMXE3C
  ✓ OK  OS UUID      ...                         ...
  ✓ Semua sinyal spoof cocok dengan identity.

  ▶ Selesai
  PERINTAH selanjutnya:
    → Login ke AdsPower seperti biasa
    → Device Anda sekarang berbeda dari hardware asli
```

## 🎯 Yang di-spoof (26 titik)

| Sinyal | Sumber asli | Hasil |
|--------|-------------|-------|
| MAC address | `os.networkInterfaces()` | random MAC (locally-administered) |
| Computer name | `process.env.COMPUTERNAME` | random `DESKTOP-XXXXXXX` |
| OS UUID (MachineGuid) | registry `HKLM\...\Cryptography` | random UUID v4 |
| Hardware UUID (SMBIOS) | `Win32_ComputerSystemProduct.UUID` | random UUID v4 |
| MAC list | semua NIC | list MAC random |
| Manufacturer | `Win32_ComputerSystemProduct.Vendor` | vendor random (12 pilihan) |
| Model | `Win32_ComputerSystemProduct.Name` | model sesuai vendor |
| Serial | `Win32_ComputerSystemProduct.IdentifyingNumber` | hex random |
| Hostname / FQDN | `os.hostname()` | sama kayak computer name |
| Kernel | `os.release()` | versi random |
| Windows product serial | `Win32_OperatingSystem.SerialNumber` | dinetralisasi (kosong) |
| device_id (telemetry) | `systemInfo.uuid.os` | dari os_uuid |

## 📝 Catatan teknis

- **Target patch**: `%APPDATA%\adspower_global\cwd_global\lib\main.min.js` (runtime, bukan asar).
- **Aman**: asar integrity check AdsPower tidak diaktifkan.
- **Auto-detect**: script cari AdsPower via registry → proses → directory scan. Portable ke komputer lain.
- **Auto-update AdsPower bisa overwrite patch** → jalankan ulang script ini.
- **Backup**: `main.min.js.bak` dibuat otomatis. Untuk restore, hapus file patch atau restore backup.
- **Identity random setiap run** — tiap jalankan script = device baru. (Tidak ada seed/opsi multi-akun di versi ini, pure satu-tombol).
- **Yang TIDAK di-spoof**: IP/Geo (server-side, perlu proxy) dan `c_id` (di bundle web frontend).

## 📁 File

```
C:\BOT\Adspower\spoof\
├── main.py                # script utama (pure stdlib, no dependency)
└── requirements.txt       # kosong (kompatibilitas)

%APPDATA%\adspower_global\cwd_global\lib\
├── main.min.js            # (di-patch saat script jalan)
└── main.min.js.bak        # backup asli (auto)
```
