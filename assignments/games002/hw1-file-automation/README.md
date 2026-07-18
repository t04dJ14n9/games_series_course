# HW1 — command-line file automation

The POSIX and PowerShell scripts implement the scored 10-point portion of the
official prompt: create `copied/`, generate `file00.txt` through `file99.txt`
with each filename as its content, and copy all 100 files. The POSIX solution
has seven executable lines, below the prompt's 20-line limit.

Run either script from an empty working directory:

```bash
bash /absolute/path/to/run.sh
pwsh -NoProfile -File /absolute/path/to/run.ps1
```

The written command-equivalence questions and optional photo-to-video exercise
are separate from the deterministic script deliverable. The required written
answers are:

| Requested behavior | Command |
|---|---|
| CMD equivalent of `diff code1.cpp code2.cpp` | `fc code1.cpp code2.cpp` |
| CMD equivalent of `grep std::vector` on standard input | `findstr /L /C:"std::vector"` |
| Linux: current-directory names containing `log` | `find . -maxdepth 1 -iname '*log*' -print` |
| CMD: current-directory names containing `log` | `dir /b /a \| findstr /i /c:"log"` |

The complete CMD pipeline that compares the two files and keeps only literal
lines containing the C++ type is:

```bat
fc code1.cpp code2.cpp | findstr /L /C:"std::vector"
```

The photo-to-video exercise is explicitly optional in the source prompt and is
not claimed as part of this submission.
