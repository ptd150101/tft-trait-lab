import json
from pathlib import Path
from solver import UNITS, TRAITS
Path(__file__).resolve().parent.joinpath('ui/data.js').write_text('window.TFT_DATA = '+json.dumps({'units':UNITS,'traits':TRAITS},ensure_ascii=False)+';\n',encoding='utf8')
