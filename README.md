# delta_trace_db

(ja) 日本語の説明は、下の[日本語](#日本語)にあります。

DeltaTraceDB is a lightweight in-memory NoSQL database that stores and searches class structures as they are.
There are a Dart version and a Python version, and both execute the same queries.

- `dart/`: the Dart package ([pub.dev](https://pub.dev/packages/delta_trace_db)). See [dart/README.md](dart/README.md).
- `python/`: the Python package ([PyPI](https://pypi.org/project/delta-trace-db/)). See [python/README.md](python/README.md).
- `check.py`: runs the tests of both packages and compares their results.
- `cross/`: the program that compares the results of both packages.

Documentation: https://masahidemori-simpleappli.github.io/delta_trace_db_docs/  
The disk-based version is in [delta_trace_db_disk](https://github.com/MasahideMori-SimpleAppli/delta_trace_db_disk).

## 日本語

DeltaTraceDB は、クラス構造をそのまま保存・検索できる、軽量なインメモリ NoSQL データベースです。
Dart版と Python版があり、どちらも同じクエリを実行します。

- `dart/`: Dart のパッケージ（[pub.dev](https://pub.dev/packages/delta_trace_db)）。使い方は [dart/README_JA.md](dart/README_JA.md)
- `python/`: Python のパッケージ（[PyPI](https://pypi.org/project/delta-trace-db/)）。使い方は [python/README_JA.md](python/README_JA.md)
- `check.py`: 両方の試験と、両言語の結果の比較をまとめて行うもの
- `cross/`: 両言語の結果を比べるプログラム

ドキュメント: https://masahidemori-simpleappli.github.io/delta_trace_db_docs/  
ディスク保存版は [delta_trace_db_disk](https://github.com/MasahideMori-SimpleAppli/delta_trace_db_disk) にあります。

## Support

This package is developed and maintained by me personally as an open-source project.  
For bug reports and feature requests, please use GitHub Issues.

If you need **paid support, consulting, or custom development**  
(e.g. priority support, design advice, or implementation help),
please contact my company:

**SimpleAppli Inc.**  
https://simpleappli.com/en/index_en.html

## About version control

The C part will be changed at the time of version upgrade.  
However, versions less than 1.0.0 may change the file structure regardless of the following rules.

- Changes such as adding variables, structure change that cause problems when reading previous
  files.
    - C.X.X
- Adding methods, etc.
    - X.C.X
- Minor changes and bug fixes.
    - X.X.C

## License

This software is released under the Apache-2.0 License, see LICENSE file.

Copyright 2025-2026 Masahide Mori

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

## Trademarks

- “Dart” and “Flutter” are trademarks of Google LLC.  
  *This package is not developed or endorsed by Google LLC.*

- “Python” is a trademark of the Python Software Foundation.  
  *This package is not affiliated with the Python Software Foundation.*

- GitHub and the GitHub logo are trademarks of GitHub, Inc.  
  *This package is not affiliated with GitHub, Inc.*