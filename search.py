#!/usr/bin/env python3
"""Lance les recherches LeBonCoin définies dans config.yaml et exporte les annonces en JSON."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.config_loader import load_config
from src.runner import run_searches
from src.watch import run_watch_loop


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Recherche automatisée LeBonCoin (multi-requêtes, multi-villes → JSON)."
    )
    parser.add_argument(
        "-c",
        "--config",
        type=Path,
        default=Path("config.yaml"),
        help="Fichier de configuration YAML (défaut : config.yaml)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("output"),
        help="Dossier de sortie pour les fichiers JSON (défaut : output/)",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Mode continu : surveille les nouvelles annonces et régénère les JSON",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=None,
        help="Intervalle entre deux cycles en mode continu (défaut : watch_interval_seconds du config)",
    )
    args = parser.parse_args()

    if not args.config.is_file():
        print(f"Configuration introuvable : {args.config}", file=sys.stderr)
        return 1

    try:
        if args.watch:
            config = load_config(args.config)
            defaults = config.get("defaults") or {}
            interval = args.interval or float(defaults.get("watch_interval_seconds", 300))
            run_watch_loop(args.config, args.output, interval)
        else:
            result = run_searches(args.config, args.output)
            print(f"\n{len(result.written)} fichier(s) mis à jour.")
    except KeyboardInterrupt:
        return 0
    except Exception as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
