"""打包/启动入口。

放在项目根，通过 `from src.main import main` 保证 src 作为包被导入，
这样 src 内部的相对导入在 PyInstaller 打包后依然有父包上下文，不会报
"attempted relative import with no known parent package"。

开发也可直接 `python app.py` 启动（等价于 `python -m src.main`）。
"""

import sys

from src.main import main

if __name__ == "__main__":
    sys.exit(main())
