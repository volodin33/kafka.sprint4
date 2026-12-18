"""Управление локальным стендом PostgreSQL → Kafka."""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
WAIT = 180
COMMANDS = {
    "up": "запустить стенд и зарегистрировать отсутствующий коннектор",
    "status": "проверить сервисы и коннектор без изменений",
    "insert": "добавить четырёх пользователей и пять заказов",
    "update": "изменить John Doe и его заказ Product A",
    "delete": "удалить Product E и Bob Brown из последнего набора",
    "run": "добавить новый набор, изменить и удалить тестовые строки",
    "down": "остановить стенд с сохранением данных",
}


def compose(*args, data=None, capture=False, timeout=60):
    result = subprocess.run(
        ["docker", "compose", *args], cwd=ROOT, input=data, check=True,
        stdout=subprocess.PIPE if capture else None, timeout=timeout,
    )
    if capture:
        return result.stdout.decode("utf-8")


def services(full=True):
    rows = compose("ps", "--format", "json", capture=True).splitlines()
    containers = {row["Service"]: row for row in map(json.loads, rows)}
    urls = {}
    names = ("postgres", "kafka", "connect", "prometheus", "grafana", "dbgate", "kafbat")
    if not full:
        names = names[:3]
    for name in names:
        row = containers.get(name, {})
        state = row.get("State", "отсутствует")
        health = row.get("Health")
        if state != "running" or (name in ("postgres", "kafka", "connect", "prometheus", "grafana") and health != "healthy"):
            raise RuntimeError(f"{name} — {health or state}. Проверьте docker compose ps.")
        if name in ("connect", "dbgate", "kafbat", "prometheus", "grafana"):
            ports = row.get("Publishers") or []
            port = next((p["PublishedPort"] for p in ports if p["URL"] == "127.0.0.1"), None)
            if not port:
                raise RuntimeError(f"Порт {name} на 127.0.0.1 не опубликован.")
            urls[name] = f"http://127.0.0.1:{port}"
        print(f"[OK] {name} — {health or state}")
    return urls


def connector_status(url):
    try:
        with urlopen(url + "/status", timeout=5) as response:
            status = json.load(response)
    except HTTPError as error:
        if error.code == 404:
            return None
        raise
    tasks = status["tasks"]
    state = status["connector"]["state"]
    task = tasks[0]["state"] if len(tasks) == 1 and tasks[0]["id"] == 0 else "не готова"
    return state, task


def register(url):
    config = (ROOT / "connect/spf4-postgres.json").read_bytes()
    request = Request(url + "/config", data=config, method="PUT",
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=30):
        print("Отправлена конфигурация spf4-postgres.")


def slot_active():
    result = compose(
        "exec", "-T", "postgres", "psql", "-U", "spf4", "-d", "spf4", "-Atc",
        "SELECT active FROM pg_replication_slots WHERE slot_name='spf4_slot'",
        capture=True, timeout=10,
    )
    return result.strip() == "t"


def check_ready(urls, deadline):
    url = urls["connect"] + "/connectors/spf4-postgres"
    status = connector_status(url)
    if deadline and status is None:
        register(url)

    while True:
        if status is None:
            reason = "spf4-postgres ещё не зарегистрирован"
        else:
            reason = f"spf4-postgres — {status[0]}, задача 0 — {status[1]}"
            if "FAILED" in status or status[0] in ("PAUSED", "STOPPED"):
                break
            if status == ("RUNNING", "RUNNING"):
                if slot_active():
                    print("[OK]", reason)
                    return
                reason = "слот spf4_slot пока не активен"
        if time.monotonic() >= deadline:
            break
        time.sleep(2)
        status = connector_status(url)
    raise RuntimeError(reason + ". Проверьте docker compose logs --tail 100 connect.")


def check_ui(url, deadline):
    while True:
        try:
            with urlopen(url, timeout=5):
                return
        except (URLError, ConnectionError, TimeoutError) as error:
            if time.monotonic() >= deadline:
                raise RuntimeError(f"Нет доступа к {url} — {error}") from error
            time.sleep(2)


def change_data(command):
    sql = b""
    if command in ("insert", "run"):
        sql += (ROOT / "db/init/03-sample-data.sql").read_bytes() + b"\n"
    if command != "insert":
        if command != "run":
            sql += f"\\set only_{command} true\n".encode()
        sql += (ROOT / "db/check-operations.sql").read_bytes()
    try:
        compose("exec", "-T", "postgres", "psql", "-X", "-U", "spf4", "-d", "spf4",
                "-v", "ON_ERROR_STOP=1", data=sql)
    except subprocess.CalledProcessError as error:
        raise RuntimeError("Проверьте вывод SQL и последний набор данных в DBgate. "
                           "Для нового набора выполните python demo.py insert.") from error


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(f"  {key:8} {value}" for key, value in COMMANDS.items()),
    )
    parser.add_argument("command", choices=COMMANDS)
    command = parser.parse_args().command
    if command == "down":
        compose("down", timeout=120)
        return
    deadline = 0
    if command == "up":
        compose("config", "--quiet")
        compose("pull", "--policy", "missing", "--ignore-buildable", timeout=600)
        compose("build", "connect", timeout=600)
        deadline = time.monotonic() + WAIT
        compose("up", "-d", "--wait", "--wait-timeout", str(WAIT), timeout=WAIT + 10)
    urls = services(command in ("up", "status"))
    check_ready(urls, deadline)
    if command in ("up", "status"):
        check_ui(urls["dbgate"], deadline)
        check_ui(urls["kafbat"], deadline)
        check_ui(urls["prometheus"], deadline)
        check_ui(urls["grafana"], deadline)
        print(f"DBgate     {urls['dbgate']}\nKafbat UI  {urls['kafbat']}\nPrometheus {urls['prometheus']}\nGrafana    {urls['grafana']}")
    else:
        change_data(command)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError, ValueError, KeyError) as error:
        sys.exit(f"Ошибка: {error}")
    except KeyboardInterrupt:
        sys.exit(130)
