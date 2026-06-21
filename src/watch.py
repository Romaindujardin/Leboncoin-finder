import time
from pathlib import Path

from .config_loader import load_config
from .paths import recap_paths
from .runner import run_searches


def run_watch_loop(
    config_path: Path,
    output_dir: Path,
    interval_seconds: float,
) -> None:
    recap_path, _ = recap_paths(output_dir)
    if recap_path.is_file():
        print(
            f"Surveillance active — intervalle {interval_seconds:.0f}s "
            "(Ctrl+C pour arrêter)\n"
        )
    else:
        print(
            f"Première exécution — baseline à créer "
            f"(intervalle {interval_seconds:.0f}s ensuite)\n"
        )

    cycle = 0
    while True:
        cycle += 1
        try:
            result = run_searches(config_path, output_dir, watch=True)
            if result.is_baseline:
                print(
                    f"Boucle {cycle} — baseline ({result.total_ads} annonces, "
                    f"{result.total_gold} gold)"
                )
            elif result.new_ads_total > 0:
                print(
                    f"Boucle {cycle} — {result.new_ads_total} nouvelle(s) annonce(s) "
                    f"(récap : {result.total_ads}, {result.total_gold} gold)"
                )
            else:
                print(f"Boucle {cycle} — rien")
        except KeyboardInterrupt:
            print("\nArrêt du mode continu.")
            raise
        except Exception as exc:
            print(f"Boucle {cycle} — erreur : {exc}")
        time.sleep(interval_seconds)
