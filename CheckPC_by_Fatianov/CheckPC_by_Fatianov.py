import socket
import subprocess
from pathlib import Path


# =========================================================
# МОДУЛЬ ХРАНЕНИЯ РЕЗУЛЬТАТОВ ПРОВЕРОК
# В этом модуле хранятся результаты всех выполненных тестов.
# =========================================================
results = {
    "internet": "Проверка не выполнялась",
    "antivirus_installed": "Проверка не выполнялась",
    "firewall_installed": "Проверка не выполнялась",
    "antivirus_working": "Проверка не выполнялась",
    "firewall_working": "Проверка не выполнялась",
}


# =========================================================
# МОДУЛЬ СПРАВОЧНЫХ ДАННЫХ
# Здесь указаны пути к антивирусам и названия процессов,
# по которым определяется наличие и работа антивируса.
# =========================================================
ANTIVIRUS_PATHS = {
    "Windows Defender": [
        r"C:\Program Files\Windows Defender",
        r"C:\ProgramData\Microsoft\Windows Defender",
    ],
    "Kaspersky": [
        r"C:\Program Files (x86)\Kaspersky Lab",
        r"C:\Program Files\Kaspersky Lab",
    ],
    "ESET": [
        r"C:\Program Files\ESET",
        r"C:\Program Files (x86)\ESET",
    ],
    "Avast": [
        r"C:\Program Files\Avast Software",
        r"C:\Program Files (x86)\Avast Software",
    ],
    "Dr.Web": [
        r"C:\Program Files\DrWeb",
        r"C:\Program Files (x86)\DrWeb",
    ],
}

ANTIVIRUS_PROCESSES = {
    "Windows Defender": ["MsMpEng.exe"],
    "Kaspersky": ["avp.exe"],
    "ESET": ["egui.exe", "ekrn.exe"],
    "Avast": ["AvastUI.exe", "AvastSvc.exe"],
    "Dr.Web": ["dwservice.exe", "spideragent.exe"],
}


# =========================================================
# ВСПОМОГАТЕЛЬНЫЙ МОДУЛЬ ДЕКОДИРОВАНИЯ
# Нужен для корректного чтения вывода системных команд Windows.
# =========================================================
def safe_decode(data: bytes) -> str:
    for enc in ("utf-8", "cp866", "cp1251", "latin-1"):
        try:
            return data.decode(enc)
        except Exception:
            continue
    return data.decode("utf-8", errors="ignore")


# =========================================================
# ВСПОМОГАТЕЛЬНЫЙ МОДУЛЬ ЗАПУСКА СИСТЕМНЫХ КОМАНД
# Выполняет системные команды и возвращает код, stdout и stderr.
# =========================================================
def run_command(command):
    completed = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=False,
        shell=False
    )

    stdout = safe_decode(completed.stdout)
    stderr = safe_decode(completed.stderr)

    return completed.returncode, stdout, stderr


# =========================================================
# МОДУЛЬ ПРОВЕРКИ ПОДКЛЮЧЕНИЯ К ИНТЕРНЕТУ
# Проверяет доступность нескольких внешних узлов.
# =========================================================
def check_internet():
    test_hosts = [
        ("8.8.8.8", 53),
        ("1.1.1.1", 53),
        ("ya.ru", 80),
    ]

    for host, port in test_hosts:
        try:
            socket.create_connection((host, port), timeout=3)
            results["internet"] = "Интернет подключен"
            print("\n[OK] Подключение к интернету есть.")
            return
        except Exception:
            pass

    results["internet"] = "Интернет отсутствует"
    print("\n[!] Подключение к интернету отсутствует.")


# =========================================================
# МОДУЛЬ ПРОВЕРКИ НАЛИЧИЯ АНТИВИРУСА
# Определяет, установлен ли антивирус по наличию папок.
# =========================================================
def check_antivirus_installed():
    found = []

    for av_name, paths in ANTIVIRUS_PATHS.items():
        for path in paths:
            if Path(path).exists():
                found.append(av_name)
                break

    if found:
        results["antivirus_installed"] = "Установлен: " + ", ".join(found)
        print("\n[OK] Антивирус обнаружен:", ", ".join(found))
    else:
        results["antivirus_installed"] = "Антивирус не обнаружен"
        print("\n[!] Антивирус не обнаружен.")


# =========================================================
# МОДУЛЬ ПРОВЕРКИ НАЛИЧИЯ МЕЖСЕТЕВОГО ЭКРАНА
# Проверяет, доступен ли системный брандмауэр Windows.
# =========================================================
def check_firewall_installed():
    try:
        code, stdout, stderr = run_command(["netsh", "advfirewall", "show", "allprofiles"])

        if code == 0 and stdout.strip():
            results["firewall_installed"] = "Межсетевой экран установлен"
            print("\n[OK] Межсетевой экран обнаружен.")
        else:
            results["firewall_installed"] = "Межсетевой экран не обнаружен"
            print("\n[!] Межсетевой экран не обнаружен.")
    except Exception as e:
        results["firewall_installed"] = "Ошибка определения межсетевого экрана"
        print(f"\n[!] Не удалось определить наличие межсетевого экрана: {e}")


# =========================================================
# МОДУЛЬ ПРОВЕРКИ РАБОТОСПОСОБНОСТИ АНТИВИРУСА
# Проверяет активность антивируса по списку процессов.
# =========================================================
def check_antivirus_working():
    try:
        code, stdout, stderr = run_command(["tasklist"])
        process_list = stdout.lower()
        active_av = []

        for av_name, process_names in ANTIVIRUS_PROCESSES.items():
            for proc in process_names:
                if proc.lower() in process_list:
                    active_av.append(av_name)
                    break

        if active_av:
            results["antivirus_working"] = "Работает: " + ", ".join(active_av)
            print("\n[OK] Антивирус работает:", ", ".join(active_av))
        else:
            results["antivirus_working"] = "Антивирус не активен или его процессы не обнаружены"
            print("\n[!] Не удалось подтвердить работу антивируса.")
    except Exception as e:
        results["antivirus_working"] = "Ошибка проверки антивируса"
        print(f"\n[!] Ошибка при проверке антивируса: {e}")


# =========================================================
# МОДУЛЬ ПРОВЕРКИ РАБОТОСПОСОБНОСТИ МЕЖСЕТЕВОГО ЭКРАНА
# Определяет, включен ли межсетевой экран и работает ли он.
# =========================================================
def check_firewall_working():
    try:
        code, stdout, stderr = run_command(["netsh", "advfirewall", "show", "allprofiles"])
        output = stdout.lower()

        if code != 0:
            results["firewall_working"] = "Ошибка проверки межсетевого экрана"
            print("\n[!] Не удалось получить состояние межсетевого экрана.")
            return

        if "on" in output or ("состояние" in output and ("вкл" in output or "включ" in output)):
            results["firewall_working"] = "Межсетевой экран включен и работает"
            print("\n[OK] Межсетевой экран включен.")
        else:
            results["firewall_working"] = "Межсетевой экран выключен или работает некорректно"
            print("\n[!] Межсетевой экран выключен или работает некорректно.")
    except Exception as e:
        results["firewall_working"] = "Ошибка проверки межсетевого экрана"
        print(f"\n[!] Ошибка при проверке межсетевого экрана: {e}")


# =========================================================
# МОДУЛЬ ВЫВОДА РЕЗУЛЬТАТОВ
# Показывает пользователю итоговую информацию по всем проверкам.
# =========================================================
def show_results():
    print("\n" + "=" * 50)
    print("РЕЗУЛЬТАТЫ ПРОВЕРКИ")
    print("=" * 50)
    print(f"1. Интернет: {results['internet']}")
    print(f"2. Наличие антивируса: {results['antivirus_installed']}")
    print(f"3. Наличие межсетевого экрана: {results['firewall_installed']}")
    print(f"4. Работоспособность антивируса: {results['antivirus_working']}")
    print(f"5. Работоспособность межсетевого экрана: {results['firewall_working']}")
    print("=" * 50)


# =========================================================
# МОДУЛЬ ОТОБРАЖЕНИЯ МЕНЮ
# Показывает пользователю список доступных действий.
# =========================================================
def show_menu():
    print("\n" + "=" * 61)
    print("ПРОГРАММА ПРОВЕРКИ АНТИВИРУСА И МЕЖСЕТЕВОГО ЭКРАНА by Fatinov")
    print("=" * 61)
    print("1 - Проверить подключение к интернету")
    print("2 - Проверить наличие антивируса")
    print("3 - Проверить наличие межсетевого экрана")
    print("4 - Проверить работоспособность антивируса")
    print("5 - Проверить работоспособность межсетевого экрана")
    print("6 - Вывести результаты")
    print("7 - Выполнить все проверки")
    print("0 - Выход")
    print("=" * 61)


# =========================================================
# МОДУЛЬ КОМПЛЕКСНОЙ ПРОВЕРКИ
# Последовательно запускает все основные проверки.
# =========================================================
def run_all_checks():
    check_internet()
    check_antivirus_installed()
    check_firewall_installed()
    check_antivirus_working()
    check_firewall_working()
    show_results()


# =========================================================
# ГЛАВНЫЙ МОДУЛЬ УПРАВЛЕНИЯ ПРОГРАММОЙ
# Обрабатывает выбор пользователя и управляет логикой меню.
# =========================================================
def main():
    while True:
        show_menu()
        choice = input("Введите номер действия: ").strip()

        if choice == "1":
            check_internet()
        elif choice == "2":
            check_antivirus_installed()
        elif choice == "3":
            check_firewall_installed()
        elif choice == "4":
            check_antivirus_working()
        elif choice == "5":
            check_firewall_working()
        elif choice == "6":
            show_results()
        elif choice == "7":
            run_all_checks()
        elif choice == "0":
            print("\nЗавершение работы программы.")
            break
        else:
            print("\n[!] Неверный ввод. Повторите попытку.")


# =========================================================
# ТОЧКА ВХОДА В ПРОГРАММУ
# С этого места начинается выполнение программы.
# =========================================================
if __name__ == "__main__":
    main()