#!/usr/bin/env python3
"""
Mostra as últimas contas que um perfil do Instagram começou a seguir.

O Instagram não oferece uma API pública com a data em que alguém seguiu outra
conta. Este programa usa as duas fontes confiáveis e permitidas:

1. export  -> o arquivo "following.json" (ou .html) da exportação de dados da
              própria conta (Configurações > Central de Contas > Suas
              informações e permissões > Baixar suas informações). Ele traz a
              data exata de cada "seguir".

2. diff    -> compara duas "fotografias" (listas de usernames salvas em datas
              diferentes) e mostra quem entrou na lista de seguidos entre elas.
              Útil para qualquer lista que você consiga salvar (txt, csv ou json).

Uso:
    python ultimos_seguidos.py export following.json -n 20
    python ultimos_seguidos.py diff lista_antiga.txt lista_nova.txt

Apenas biblioteca padrão do Python 3.8+.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


# --------------------------------------------------------------------------- #
# Modo "export": lê a exportação oficial de dados do Instagram
# --------------------------------------------------------------------------- #
def _entries_from_json(data) -> list[tuple[str, int | None]]:
    """Extrai (username, timestamp) de following.json em qualquer formato conhecido."""
    if isinstance(data, dict):
        # Formato atual: {"relationships_following": [...]}
        items = None
        for key, value in data.items():
            if key.startswith("relationships_") and isinstance(value, list):
                items = value
                break
        if items is None:
            items = next((v for v in data.values() if isinstance(v, list)), [])
    elif isinstance(data, list):
        items = data
    else:
        return []

    result: list[tuple[str, int | None]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        title = item.get("title") or ""
        for s in item.get("string_list_data") or [{}]:
            username = s.get("value") or title
            if not username and s.get("href"):
                username = s["href"].rstrip("/").rsplit("/", 1)[-1]
            if username:
                result.append((username, s.get("timestamp")))
    return result


_HTML_ROW = re.compile(
    r'href="https?://(?:www\.)?instagram\.com/(?:_u/)?([^"/?]+)/?"[^>]*>.*?</a>'
    r".*?<div>([^<]+)</div>",
    re.S,
)
_HTML_DATE_FORMATS = ("%b %d, %Y %I:%M %p", "%b %d, %Y, %I:%M %p", "%d de %b de %Y %H:%M")


def _entries_from_html(text: str) -> list[tuple[str, int | None]]:
    result = []
    for username, date_str in _HTML_ROW.findall(text):
        date_str = html.unescape(date_str).strip()
        ts = None
        for fmt in _HTML_DATE_FORMATS:
            try:
                ts = int(datetime.strptime(date_str, fmt).replace(tzinfo=timezone.utc).timestamp())
                break
            except ValueError:
                pass
        result.append((username, ts))
    return result


def load_export(path: Path) -> list[tuple[str, int | None]]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".html", ".htm"):
        return _entries_from_html(text)
    return _entries_from_json(json.loads(text))


def cmd_export(args) -> int:
    entries = load_export(Path(args.arquivo))
    if not entries:
        print("Nenhum perfil encontrado. Confira se é o arquivo following.json da exportação.",
              file=sys.stderr)
        return 1

    if args.desde:
        limite = int(datetime.fromisoformat(args.desde).replace(tzinfo=timezone.utc).timestamp())
        entries = [e for e in entries if e[1] and e[1] >= limite]

    entries.sort(key=lambda e: e[1] or 0, reverse=True)
    entries = entries[: args.n] if args.n > 0 else entries

    if args.json:
        print(json.dumps(
            [{"username": u, "seguido_em": _fmt(ts), "url": f"https://www.instagram.com/{u}/"}
             for u, ts in entries],
            ensure_ascii=False, indent=2))
        return 0

    print(f"Últimas {len(entries)} contas seguidas (mais recente primeiro):\n")
    for i, (username, ts) in enumerate(entries, 1):
        print(f"{i:>3}. {_fmt(ts):<19}  @{username}")
    return 0


def _fmt(ts: int | None) -> str:
    if not ts:
        return "data desconhecida"
    return datetime.fromtimestamp(ts).strftime("%d/%m/%Y %H:%M")


# --------------------------------------------------------------------------- #
# Modo "diff": compara duas listas salvas em momentos diferentes
# --------------------------------------------------------------------------- #
def load_usernames(path: Path) -> list[str]:
    """Aceita .txt (um por linha), .csv (coluna username/primeira coluna) ou .json."""
    suffix = path.suffix.lower()
    text = path.read_text(encoding="utf-8")
    if suffix == ".json":
        data = json.loads(text)
        if isinstance(data, list) and all(isinstance(x, str) for x in data):
            names = data
        else:
            names = [u for u, _ in _entries_from_json(data)]
    elif suffix == ".csv":
        rows = list(csv.reader(text.splitlines()))
        if rows and "username" in [c.strip().lower() for c in rows[0]]:
            idx = [c.strip().lower() for c in rows[0]].index("username")
            rows = rows[1:]
        else:
            idx = 0
        names = [r[idx] for r in rows if len(r) > idx]
    else:
        names = text.splitlines()
    return [n.strip().lstrip("@").lower() for n in names if n.strip()]


def cmd_diff(args) -> int:
    antiga = load_usernames(Path(args.antiga))
    nova = load_usernames(Path(args.nova))
    set_antiga = set(antiga)
    set_nova = set(nova)

    # Mantém a ordem da lista nova (no app, a lista "Seguindo" vem da mais recente)
    novos = [u for u in dict.fromkeys(nova) if u not in set_antiga]
    removidos = [u for u in dict.fromkeys(antiga) if u not in set_nova]

    print(f"Passou a seguir ({len(novos)}):")
    for u in novos:
        print(f"  + @{u}")
    if not args.so_novos:
        print(f"\nDeixou de seguir ({len(removidos)}):")
        for u in removidos:
            print(f"  - @{u}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Últimas pessoas que um perfil do Instagram seguiu.")
    sub = p.add_subparsers(dest="modo", required=True)

    e = sub.add_parser("export", help="ler following.json/.html da exportação de dados")
    e.add_argument("arquivo")
    e.add_argument("-n", type=int, default=20, help="quantas mostrar (0 = todas). Padrão: 20")
    e.add_argument("--desde", help="só seguidos a partir desta data (AAAA-MM-DD)")
    e.add_argument("--json", action="store_true", help="saída em JSON")
    e.set_defaults(func=cmd_export)

    d = sub.add_parser("diff", help="comparar duas listas de seguidos")
    d.add_argument("antiga")
    d.add_argument("nova")
    d.add_argument("--so-novos", action="store_true", help="mostrar só os novos seguidos")
    d.set_defaults(func=cmd_diff)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
