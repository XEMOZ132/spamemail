#!/usr/bin/env python3
# pretty_send.py — Simple & pretty Gmail sender for Termux
# WARNING: Use only for legitimate purposes. Do not use to spam or harass.

import os
import smtplib
import time
import sys
from getpass import getpass
from email.message import EmailMessage
from datetime import datetime

# ===== CONFIG (ubah di sini atau set env vars EMAIL_SENDER / EMAIL_APP_PASSWORD) =====
SENDER = os.getenv("EMAIL_SENDER") or "fire.send482@gmail.com"
APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD") or "dpusbvnihmvncaob"
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
CONFIRM_THRESHOLD = 50   # minta konfirmasi kalau jumlah > ini
LOGFILE = "pretty_send.log"
# =====================================================================================

# Terminal color codes (simple)
R = '\033[31m'
G = '\033[32m'
Y = '\033[33m'
C = '\033[36m'
W = '\033[0m'
BOLD = '\033[1m'

def clear():
    os.system("cls" if os.name == "nt" else "clear")

def banner():
    print(f"{C}{BOLD}")
    print("  ____            _       _   _           _ ")
    print(" |  _ \\ ___  __ _(_) __ _| \\ | | ___  ___| |")
    print(" | |_) / _ \\/ _` | |/ _` |  \\| |/ _ \\/ __| |")
    print(" |  __/  __/ (_| | | (_| | |\\  |  __/\\__ \\_|")
    print(" |_|   \\___|\\__, |_|\\__,_|_| \\_|\\___||___(_)")
    print("             |___/                          ")
    print(f"{W}")
    print(f"{Y}Simple Pretty Gmail Sender — gunakan hanya untuk keperluan legal{W}\n")

def prompt_inputs():
    # Target email first
    target = input(f"{C}1) Email tujuan:{W} ").strip()
    while not target or "@" not in target:
        print(f"{R}Alamat email tidak valid. Coba lagi.{W}")
        target = input(f"{C}1) Email tujuan:{W} ").strip()

    # Subject (optional)
    subject = input(f"{C}2) Subject (enter = No subject):{W} ").strip()
    if not subject:
        subject = "No subject"

    # Message (multi-line support)
    print(f"{C}3) \\n. Tekan Enter :{W}")
    raw = input().replace("\\n", "\n")
    body = raw if raw else ""

    # Jumlah
    while True:
        jumlah_str = input(f"{C}4) Jumlah kirim (angka):{W} ").strip()
        try:
            jumlah = int(jumlah_str)
            if jumlah <= 0:
                raise ValueError()
            break
        except:
            print(f"{R}Masukkan angka > 0.{W}")

    return target, subject, body, jumlah

def confirm(total):
    print()
    print(f"{Y}Total pesan yang akan dikirim: {total}{W}")
    if total >= CONFIRM_THRESHOLD:
        print(f"{R}PERINGATAN: jumlah besar ({total}) — pastikan penerima setuju.{W}")
    ans = input(f"{C}Ketik {BOLD}YES{W}{C} untuk konfirmasi, ketik apapun untuk batal:{W} ").strip()
    return ans == "YES", "yes"

def build_msg(sender, to_addr, subject, body):
    m = EmailMessage()
    m["From"] = sender
    m["To"] = to_addr
    m["Subject"] = subject
    m.set_content(body)
    return m

def human_time(sec):
    return f"{round(sec,1)}s"

def send_and_show_progress(sender, password, to_addr, subject, body, count, delay=1.0):
    stats = {"requested": count, "sent": 0, "failed": 0}
    errors = []

    try:
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30)
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(sender, password)
    except Exception as e:
        print(f"{R}[ERR] Gagal login/koneksi SMTP: {e}{W}")
        return stats, [("auth", str(e))]

    msg = build_msg(sender, to_addr, subject, body)
    start = time.time()
    print(f"\n{C}Mulai mengirim...{W}")

    for i in range(1, count + 1):
        try:
            server.send_message(msg)
            stats["sent"] += 1
            status = f"{G}OK{W}"
        except Exception as e:
            stats["failed"] += 1
            errors.append((i, str(e)))
            status = f"{R}ERR{W}"
        # progress line
        pct = int((i / count) * 100)
        eta = human_time((time.time() - start) / i * (count - i)) if i>0 else "?"
        sys.stdout.write(f"\r[{i}/{count}] [{pct:3d}%] - {status} - ETA: {eta}   ")
        sys.stdout.flush()
        # delay
        try:
            time.sleep(delay)
        except KeyboardInterrupt:
            print("\n" + R + "Dihentikan oleh pengguna." + W)
            break

    print()  # newline after progress
    try:
        server.quit()
    except:
        pass

    duration = time.time() - start
    return stats, errors, duration

def log_result(entry):
    try:
        with open(LOGFILE, "a") as f:
            f.write(entry + "\n")
    except:
        pass

def main():
    clear()
    banner()
    # show sender info (masked password)
    send_mask = SENDER if SENDER else "(not set)"
    print(f"[From] {send_mask}")
    if not SENDER:
        print(f"{Y}NOTE: Set SENDER in script or set EMAIL_SENDER env var.{W}")
    if not APP_PASSWORD:
        print(f"{Y}NOTE: Set APP_PASSWORD in script or set EMAIL_APP_PASSWORD env var.{W}")

    target, subject, body, jumlah = prompt_inputs()
    total = jumlah
    if not confirm(total):
        print(f"{R}Dibatalkan oleh pengguna.{W}")
        return

    print(f"\n{C}Mengirim ke: {target}{W}")
    # default delay small to avoid hitting provider too fast
    delay = 1.0

    stats, errors, duration = send_and_show_progress(SENDER, APP_PASSWORD, target, subject, body, jumlah, delay)

    # ringkasan
    print(f"\n{BOLD}=== RINGKASAN ==={W}")
    print(f"Target    : {target}")
    print(f"Subject   : {subject}")
    print(f"Requested : {stats['requested']}")
    print(f"Sent      : {stats['sent']}")
    print(f"Failed    : {stats['failed']}")
    print(f"Durasi    : {round(duration,2)} detik")
    if errors:
        print(f"\n{R}Contoh error:{W}")
        for idx, err in errors[:5]:
            print(f" - attempt {idx}: {err}")

    # simpan log
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%SZ")
    entry = f"{now} | from={SENDER} | to={target} | req={stats['requested']} | sent={stats['sent']} | failed={stats['failed']} | dur={round(duration,2)}s"
    log_result(entry)
    print(f"\nLog disimpan di: {LOGFILE}\n")
    print(f"{G}Selesai. Terima kasih. Jangan gunakan untuk spam.{W}")

if __name__ == "__main__":
    main()
