# Linux Command Cheat Sheet (WSL Ubuntu)

---

## 1. Moving around

| Command | What it does |
|---|---|
| `pwd` | Shows your current folder ("print working directory") |
| `ls` | Lists files. `ls -l` shows details, `ls -la` also shows hidden files |
| `cd /etc` | Goes to a folder. `cd ..` goes up one, `cd ~` goes home, `cd -` goes back |
| `whoami` | Shows your username |

**Paths to know:**
- `/home/you` is your home folder (`~`)
- `/etc` holds config files
- `/var/log` holds logs
- `/tmp` is scratch space
- In WSL, your Windows drive is at `/mnt/c`

---

## 2. Working with files

| Command | What it does |
|---|---|
| `cat file.txt` | Prints a whole file |
| `less file.txt` | Scrolls through a big file (`q` to quit, `/word` to search) |
| `head -n 5 file.txt` | First 5 lines |
| `tail -n 5 file.txt` | Last 5 lines |
| `tail -f /var/log/syslog` | **Watches a log live** as new lines arrive (Ctrl+C to stop) |
| `touch a.txt` | Creates an empty file |
| `mkdir backups` | Creates a folder |
| `cp a.txt b.txt` | Copies a file |
| `mv a.txt backups/` | Moves or renames a file |
| `rm a.txt` | **Deletes with no undo.** Never use `rm -rf` unless you are 100% sure of the path |
| `nano a.txt` | Simple text editor (Ctrl+O saves, Ctrl+X exits) |
| tar -cf test.tar file1 file 2 | archiving
| tar -tf test.tar | see whats inside
| tar -xf test.tar | extract
| tar -zcf test.tar file1 file2 | compress
| bzip2 | gzip | xz -- compress
| bunzip2 | gunzip | unzx ---- unzip
| bzcat | zcat | xzcat -- read while uncompressed
| locate city.txt | find path
| updatedb
| find /home/zubmkd/ -name city.txt
| > overwrites file
| >> apend at the end of file 
| echo $SHELL > shell.txt
| cat missing_file 2>> shell.txt | use 2> for error messages
| echo $SHELL | tee shell.txt  --- stll does the echo command and aslo adds to file







---

## 3. Searching and pipes 

A **pipe** (`|`) sends the output of one command into the next, like an assembly line.

| Command | What it does |
|---|---|
| `grep "error" file.txt` | Shows lines containing "error" |
| `grep -i "error" file.txt` | Ignores upper/lower case |
| `grep -v "debug" file.txt` | Shows lines that do **not** contain "debug" |
| `grep -rn "snmp" /etc` | Searches inside every file in a folder (`-r`), with line numbers (`-n`) |
| `grep -c "error" file.txt` | Counts matching lines |
| `find /var/log -name "*.log"` | Finds files by name |
| `wc -l file.txt` | Counts lines |
| `sort file.txt \| uniq -c` | Counts how many times each line appears |
| `cut -d "," -f 1 file.csv` | Takes column 1 of a comma-separated file |
| `awk '{print $1}' file.txt` | Prints the first word of every line |
| `sed 's/old/new/' file.txt` | Replaces text (prints the result and leaves the file alone) |
| grep -w exam examples.txt | search exaact words
| grep -vw exam examples.txt | ignore specific word
| grep -A1 Arsenal soccer.txt | print that and one more after
| grep -B1 Liverpool soccer.txt | print that and one before
| 







**Example:** "How many failed logins are there per IP?"

```bash
grep "Failed password" /var/log/auth.log | awk '{print $11}' | sort | uniq -c | sort -rn | head
```

Read it left to right: find failed logins, take the IP column, sort, count duplicates, sort by count, show the top 10.

**Saving output:**
- `>` writes to a file (and replaces it)
- `>>` adds to the end of a file
- `2>&1` merges error messages into the same output

---

## 4. Permissions and sudo

Run `ls -l` and you'll see something like:

```
-rwxr-xr-- 1 zub zub 120 Nov 27 script.sh
```

- The first letter is the type (`-` file, `d` folder).
- Then three groups of three: **owner, group, everyone else**.
- `r` = read, `w` = write, `x` = run.

| Command | What it does |
|---|---|
| `chmod +x script.sh` | Makes a script runnable |
| `chmod 600 file` | Only the owner can read and write |
| `chown zub:zub file` | Changes the owner and group |
| `sudo command` | Runs one command with admin rights |

**Permission numbers:** r=4, w=2, x=1, added together.
- 7 = rwx
- 6 = rw-
- 5 = r-x
- 4 = r--

** lock down files that hold secrets with `chmod 600`."

---

## 5. Processes and services

| Command | What it does |
|---|---|
| `ps aux` | Lists all running processes |
| `ps aux \| grep nginx` | Finds a specific process |
| `top` or `htop` | Live view of CPU and memory use (`q` to quit) |
| `kill 1234` | Politely stops process number 1234 |
| `kill -9 1234` | Forces it to stop (last resort) |
| `systemctl status ssh` | Is a service running? |
| `sudo systemctl restart ssh` | Restarts it (also `start`, `stop`, `enable` = start at boot) |
| `journalctl -u ssh -n 50` | Last 50 log lines for a service |
| `journalctl -u ssh -f` | Watch that service's logs live |

| `sudo find / -name "firefox.deb" 2>/dev/null` | chack path of file

| `systemctl get-default` | check default sys target
| `sudo systemctl set-default multi-user.target` | change it |
| `sudo file /root/firefox.deb` | check file type
| `lspci | grep -i ethernet` | check stuff plugged into the motherboard


|instal package on redhat
| `rpm -ivh telnet.rpm` | install package
| `rpm -e telnet.rpm` | uninstall
| `rpm -qi firefox` | # info about an installed package
| `rpm -Uvh telnet.rpm` | update
|` rpm -Vf <path>` | check path of package
| `yum install httpd` | install 
|`yum repolist` | list of repos
|`yum provides scp ` | tells you what to install for what command 
|`yum remove httpd` | uninstall
|`yum update telnet` | update package
||| rpm when local and yum downloads

|install on debian
| `dpkg -i telnet.deb` | install
|`dpkg -r telnet.deb` | uninstall
|sudo dpkg -P firefox          # purge (removes config files too)
dpkg -l                       # list ALL installed packages
dpkg -l | grep tcpdump        # check if one package is installed
dpkg -s tcpdump               # status + info about a package
Package info	dpkg -s pkg

apt install
apt update
apt upgrade
apt remove
apt search 
apt list 





**WSL note:** if `systemctl` says systemd isn't running, that is a WSL setting, not a mistake. Real servers will have it.
#systemctl status to check a service, journalctl -u to read why it failed, and ps aux when looking for a process

---

## 6. Networking commands

| Command | What it does |
|---|---|
| `ip addr` | Shows your IP addresses (old name: `ifconfig`) |
| `ip addr add 10.10.10.10/24 dev eth0` | assign
| `ip route` | Shows the routing table, including the default gateway |
| `route`  | shows routing table better
| `ip route add` 10.10.11.0/24 via 10.10.10.1 |
| `ip route add` default via 10.10.10.1 |
| set in /etc/network/interfaces
| `ip neigh` | Shows the ARP table (IP to MAC) |
| `ss -tulpn` | Shows listening ports and which process owns them (t=TCP, u=UDP, l=listening, p=process, n=numbers) |
| `ping -c 4 8.8.8.8` | Sends 4 pings and stops |
| `traceroute 8.8.8.8` | Shows each hop on the path |
| `dig example.com` | Looks up DNS (`dig +short example.com` for just the answer) |
| `curl -I https://example.com` | Fetches only the headers, handy for checking status codes |
| `curl -s URL \| jq` | Pretty-prints a JSON API reply |
| `ssh user@10.0.0.1` | Logs in to a remote machine |
| ssh-keygen -t rsa | generate keypair | public key in /home/zubmkd/.ssh/id_rsa.pub
| ssh-copy-id zubmkd@host | copies key over
| `scp file user@10.0.0.1:/tmp/` | Copies a file over SSH |
| scp -pr | directory and permissions
| `sudo tcpdump -i eth0 port 53` | Captures live packets (Ctrl+C to stop) |
|
|cat >> /etc/hosts
|dns config file : cat /etc/resolv.conf
| /etc/hosts : has resolutions
| /etc/nsswitch.conf dns order
| ip link - see interface


---

## 7. System health

| Command | What it does |
|---|---|
| `df -h` | Disk space per drive (`-h` = human-readable) |
| `du -sh /var/log` | How big a folder is |
| `free -h` | Memory use |
| `uptime` | How long it's been up, plus the load average |
| `history` | Your past commands (Ctrl+R searches them) |
| `man grep` | Manual for a command (`q` to quit) |
| `grep --help` | Short help |
|
|
|

---

## 8. Cron (scheduled jobs)

`crontab -e` opens your schedule. Each line has **five time fields, then the command**:

```
# minute hour day-of-month month day-of-week  command
30 2 * * *   /home/zub/backup.sh      # every day at 2:30 AM
0 */4 * * *  /home/zub/check.sh       # every 4 hours
```

`crontab -l` lists your jobs.

---

## 9. Keyboard tricks that save time

- **Tab** auto-completes file and command names.
- **Ctrl+C** stops a running command.
- **Up arrow** or **Ctrl+R** brings back old commands.
- **`!!`** repeats the last command (`sudo !!` repeats it with sudo).