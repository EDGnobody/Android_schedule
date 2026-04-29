# Development Workflow

## Android Source Setup

- Install Ubuntu for Android source build work.
- Configure SSH remote access and use VSCode + SSH for code editing.
- If Android SDK/source archives are split, merge first:

```bash
cat 02、android12_sdk.zip.* > android12_sdk.zip
```

- Extract the archive, then sync local repo metadata/source:

```bash
.repo/repo/repo sync -l -j12
```

## Build

```bash
source build/envsetup.sh
lunch XXX-userdebug
./build.sh -UKA -J12
./build.sh -u
```

`./build.sh -u` creates `update.img`.

## Flash

```bash
adb reboot loader
sudo ../../RKTools/linux/Linux_Upgrade_Tool/upgrade_tool_v2.17_for_linux/upgrade_tool UF update.img
```

## Git Workflow Notes

For a fresh source tree:

```bash
git init
git add .
git remote add origin https://XXX
git push -u origin master
```

For normal work:

```bash
git status
git add .
git commit -m "提交的说明"
git push
```

Use amend/force-push only when the user explicitly wants history rewritten:

```bash
git commit --amend
git push --force
```

## Device Tools

Install ADB on Linux:

```bash
sudo apt install adb
```

eadb workflow:

```bash
cargo install eadb
adb root
eadb prepare
eadb shell
```

bpftrace workflow inside eadb shell:

```bash
apt install bpftrace
apt install linux-headers-generic
bpftrace -l
bpftrace -lv 'XXX'
bpftrace xx.bt
```

ftrace location:

```bash
/sys/kernel/debug/tracing
```

Example sched wakeup tracing:

```bash
echo 1 > ./events/sched/sched_wakeup/enable
echo > trace_pipe
echo 1 > tracing_on
cat trace_pipe
echo 0 > tracing_on
```

## Local Repository Note

At skill creation time, the local project workspace only contained a placeholder `main.py`. Build, kernel, and Framework source paths in the references are Android source-tree paths, not files currently present in this small local folder.
