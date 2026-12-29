操作方法！！
ステージセレクト…１から９キー
矢印キー…移動＆ジャンプ
Oキー…自害
スペースキー…二倍速
このゲームはpygameを使っているので、
https://www.python.org/downloads/release/python-31315/
の、Windows installer (64-bit)　からダウンロードしてください
そしたら開いて、Add Python.exe to PATH にチェックをいれて、install now
をクリックしてください
そしたらインストールできるので、このテキストがあるフォルダのアドレスバーでcmdと打ちます。
黒い画面が出るので、そこで、pip install pygame==1.9.6 numpy==1.22.0 pyinstaller
と打ちます(Linuxの人などはvenvとか使ってやってください)
そしたらインストールできるので、そこで
python main.py    (python3の人もいます)
と打ってください。そうするとゲームが起動します
改造もOKです!
build.cmdを実行するとexeが生成されます
Linuxなどの人はpyinstaller --onefile --noconsole main.pyでビルドできますよ
※没データも入ってます
----------------------------------------------------------------------------------
Controls!!
Stage Select: Keys 1–9
Arrow Keys: Move & Jump
'O' Key: Commit suicide
Spacebar: Double speed
This game uses `pygame`. Please download the Windows installer (64-bit) from the following link:
https://www.python.org/downloads/release/python-31315/
Once downloaded, open the installer, check the box labeled "Add Python.exe to PATH," and click "Install Now."
After the installation is complete, go to the address bar of the folder containing this text file and type `cmd`.
A black window (command prompt) will appear; type the following command:
`pip install pygame==1.9.6 numpy==1.22.0 pyinstaller`
(If you are using Linux or a similar system, please use a tool like `venv`.)
Once the installation is finished, type:
`python main.py` (or `python3 main.py`, depending on your setup)
The game will then launch.
Feel free to modify the game!
Running `build.cmd` will generate an executable (`.exe`) file.
If you are on Linux or a similar system, you can build it using: `pyinstaller --onefile --noconsole main.py`
*Note: Unused/scrapped data is also included.
