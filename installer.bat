@echo off
rem Premiere installation sur l'ordinateur de l'eglise.
rem A relancer sans risque : chaque etape deja faite est sautee.
setlocal
cd /d "%~dp0"

rem PyTorch 2.14 au maximum : les versions suivantes ne gerent plus la Quadro P4000.
set TORCH_VERSION=2.14.*
set TORCH_INDEX=https://download.pytorch.org/whl/cu126
set VUE_URL=https://unpkg.com/vue@3.5/dist/vue.esm-browser.prod.js

echo.
echo === 1. Verification des outils ===
where python >nul 2>nul || (echo Python introuvable : installer Python 3.11 64 bits, case "Add to PATH". & goto :erreur)
where git >nul 2>nul || (echo Git introuvable. & goto :erreur)
where ffmpeg >nul 2>nul || (echo FFmpeg introuvable : l'installer et l'ajouter au PATH. & goto :erreur)
where ollama >nul 2>nul || (echo Ollama introuvable : l'installer depuis ollama.com. & goto :erreur)
nvidia-smi --query-gpu=name,driver_version --format=csv,noheader || echo ATTENTION : nvidia-smi introuvable, la carte graphique ne sera pas utilisee.
echo Le pilote NVIDIA doit etre en version 570 ou plus.

echo.
echo === 2. Reglages ===
if not exist .env (
    copy config.exemple.env .env >nul
    echo Fichier .env cree. Le completer : ENTREE_SON et HF_TOKEN.
    echo Liste des entrees son :
    ffmpeg -hide_banner -list_devices true -f dshow -i dummy 2>&1 | findstr /i "audio"
    notepad .env
    echo Relancer installer.bat une fois .env complete.
    goto :fin
)

echo.
echo === 3. Environnement Python ===
if not exist .venv\Scripts\python.exe python -m venv .venv || goto :erreur
set PY=.venv\Scripts\python.exe
%PY% -m pip install --upgrade pip || goto :erreur
%PY% -m pip install "torch==%TORCH_VERSION%" torchaudio --index-url %TORCH_INDEX% || goto :erreur
%PY% -m pip install -r requirements.txt -c contraintes.txt || goto :erreur
%PY% -c "import torch; print('PyTorch', torch.__version__, '- carte graphique :', torch.cuda.is_available())"
if not exist donnees mkdir donnees
%PY% -m pip freeze > donnees\versions.txt

echo.
echo === 4. Modeles (plusieurs Go) ===
%PY% outils\telecharger_modeles.py || goto :erreur

echo.
echo === 5. Bible Louis Segond 1910 ===
if not exist modeles\bible_lsg1910.db (%PY% outils\creer_bible.py || goto :erreur)

echo.
echo === 6. Interface ===
if not exist interface\vendor mkdir interface\vendor
if not exist interface\vendor\vue.esm-browser.prod.js (curl -L -f -o interface\vendor\vue.esm-browser.prod.js %VUE_URL% || goto :erreur)

echo.
echo === 7. Raccourcis ===
powershell -NoProfile -ExecutionPolicy Bypass -File outils\creer_raccourcis.ps1 || goto :erreur

echo.
echo Installation terminee.
echo Faire un essai de 5 minutes avec l'icone "Resume du culte", puis couper internet et recommencer.
echo Les versions installees sont notees dans donnees\versions.txt.
goto :fin

:erreur
echo.
echo ERREUR : installation interrompue. Lire le message ci-dessus.
pause
exit /b 1

:fin
pause
endlocal
