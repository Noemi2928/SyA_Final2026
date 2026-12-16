import shutil
import sys
from pathlib import Path


def resolver_directorios(script_dir: Path) -> tuple[Path, Path]:
    raiz = script_dir.parent
    backup_dir = raiz / "backupfiles"
    files_dir = raiz / "files"

    if not backup_dir.is_dir():
        raise FileNotFoundError(f"No existe la carpeta de respaldo: {backup_dir}")

    files_dir.mkdir(parents=True, exist_ok=True)
    return backup_dir, files_dir


def restaurar_desde_backup(backup_dir: Path, files_dir: Path) -> int:
    for item in files_dir.iterdir():
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()

    copiados = 0
    for item in backup_dir.iterdir():
        destino = files_dir / item.name
        if item.is_dir():
            shutil.copytree(item, destino)
        else:
            shutil.copy2(item, destino)
        copiados += 1

    return copiados


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    try:
        backup_dir, files_dir = resolver_directorios(script_dir)
        total = restaurar_desde_backup(backup_dir, files_dir)
        print(f"[RESTAURAR] Listo: {total} elemento(s) copiados desde '{backup_dir.name}' hacia '{files_dir.name}'.")
    except Exception as exc:
        print(f"[ERROR RESTAURAR] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
