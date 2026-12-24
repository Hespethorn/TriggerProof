import zipapp
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copytree,ignore_patterns

root = Path(__file__).resolve().parent
(root/'dist').mkdir(exist_ok=True)
with TemporaryDirectory() as t:
    copytree(root/'triggerproof',Path(t)/'triggerproof',ignore=ignore_patterns('__pycache__'))
    (Path(t)/'__main__.py').write_text('from triggerproof.core import main; raise SystemExit(main())', encoding='utf-8')
    zipapp.create_archive(t, root/'dist/triggerproof-0.1.0.pyz')
