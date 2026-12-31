ก่อนรัน
```lua
termux-change-repo
pkg update && pkg upgrade -y
```
# Araiwa
```lua
curl -L "https://raw.githubusercontent.com/KUYKUBZ/Rejoin/refs/heads/main/Araiwa.sh" -o Araiwa.sh
bash Araiwa.sh
```
# Beta
```lua
curl -L "https://github.com/KUYKUBZ/Rejoin/raw/refs/heads/main/tool.sh" -o tool.sh
bash tool.sh
```

#Python
```lua
pkg update -y
pkg install python curl -y

mkdir -p ~/Rejoin
cd ~/Rejoin

curl -L "https://raw.githubusercontent.com/KUYKUBZ/Rejoin/refs/heads/main/rejoin.py" -o rejoin.py

cd ~/Rejoin
python rejoin.py
```
