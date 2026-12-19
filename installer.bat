@echo off
rem Premiere installation sur l'ordinateur de l'eglise.
rem A relancer sans risque : chaque etape deja faite est sautee.
setlocal
cd /d "%~dp0"

rem PyTorch 2.14 au maximum : les versions suivantes ne gerent plus la Quadro P4000.
set TORCH_VERSION=2.14.*
set TORCH_INDEX=https://download.pytorch.org/whl/cu126
set VUE_URL=https://unpkg.com/vue@3.5/dist/vue.esm-browser.prod.js
set WINGET=winget install -e --silent --accept-source-agreements --accept-package-agreements

echo.
echo === 1. Outils (installes automatiquement s'ils manquent) ===
where winget >nul 2>nul || (echo winget introuvable : installer "App Installer" depuis le Microsoft Store. & goto :erreur)

py -3.11 --version >nul 2>nul || (
    echo Installation de Python 3.11...
    %WINGET% --id Python.Python.3.11 --override "/quiet InstallAllUsers=1 PrependPath=1 Include_launcher=1"
)
where git >nul 2>nul || (
    echo Installation de Git...
    %WINGET% --id Git.Git
)
rem FFmpeg : copie locale dans le projet (winget refuse ce paquet en administrateur)
if not exist ffmpeg\bin\ffmpeg.exe call :installer_ffmpeg || goto :erreur
where ollama >nul 2>nul || (
    echo Installation d'Ollama...
    %WINGET% --id Ollama.Ollama
)
call :rafraichir_path
set "PATH=%CD%\ffmpeg\bin;%PATH%"

py -3.11 --version >nul 2>nul || (echo Python 3.11 introuvable : fermer cette fenetre et relancer installer.bat. & goto :erreur)
where ffmpeg >nul 2>nul || (echo FFmpeg introuvable : fermer cette fenetre et relancer installer.bat. & goto :erreur)
where ollama >nul 2>nul || (echo Ollama introuvable : fermer cette fenetre et relancer installer.bat. & goto :erreur)
echo Outils prets.

echo.
echo === 2. Pilote de la carte graphique ===
set PILOTE=
for /f "tokens=1 delims=." %%v in ('nvidia-smi --query-gpu^=driver_version --format^=csv^,noheader 2^>nul') do set PILOTE=%%v
if "%PILOTE%"=="" goto :pilote_absent
if %PILOTE% LSS 570 goto :pilote_ancien
echo Pilote NVIDIA %PILOTE% : OK.
goto :reglages

:pilote_absent
echo ATTENTION : carte NVIDIA non detectee. Installer le pilote :
echo https://www.nvidia.com/fr-fr/drivers/  (Quadro P4000, Windows 11, "Studio" ou "RTX / Quadro")
pause
goto :reglages

:pilote_ancien
echo ATTENTION : pilote NVIDIA %PILOTE% trop ancien, il faut 570 ou plus :
echo https://www.nvidia.com/fr-fr/drivers/  (Quadro P4000, Windows 11)
echo Installer le pilote, redemarrer, puis relancer installer.bat.
pause

:reglages
echo.
echo === 3. Reglages (entree son et jeton Hugging Face) ===
if not exist .env (py -3.11 outils\configurer.py || goto :erreur)

echo.
echo === 4. Environnement Python (plusieurs Go, patience) ===
if not exist .venv\Scripts\python.exe (py -3.11 -m venv .venv || goto :erreur)
set PY=.venv\Scripts\python.exe
%PY% -m pip install --upgrade pip || goto :erreur
%PY% -m pip install "torch==%TORCH_VERSION%" torchaudio --index-url %TORCH_INDEX% || goto :erreur
%PY% -m pip install -r requirements.txt -c contraintes.txt || goto :erreur
%PY% -c "import torch; print('PyTorch', torch.__version__, '- carte graphique utilisee :', torch.cuda.is_available())"
if not exist donnees mkdir donnees
%PY% -m pip freeze > donnees\versions.txt

echo.
echo === 5. Modeles (environ 10 Go) ===
%PY% outils\telecharger_modeles.py || goto :erreur

echo.
echo === 6. Bible Louis Segond 1910 ===
if not exist modeles\bible_lsg1910.db (%PY% outils\creer_bible.py || goto :erreur)

echo.
echo === 7. Interface ===
if not exist interface\vendor mkdir interface\vendor
if not exist interface\vendor\vue.esm-browser.prod.js (curl -L -f -o interface\vendor\vue.esm-browser.prod.js %VUE_URL% || goto :erreur)

echo.
echo === 8. Icones et mise en veille ===
powershell -NoProfile -ExecutionPolicy Bypass -File outils\creer_raccourcis.ps1 || goto :erreur
powercfg /change standby-timeout-ac 0 >nul 2>nul
powercfg /change hibernate-timeout-ac 0 >nul 2>nul
echo Mise en veille desactivee sur secteur.

echo.
echo ============================================================
echo Installation terminee. L'application va s'ouvrir.
echo Faire un essai de 5 minutes, puis couper internet et recommencer.
echo ============================================================
start "" .venv\Scripts\pythonw.exe -m service.application
goto :fin

:installer_ffmpeg
echo Installation de FFmpeg (environ 100 Mo)...
curl -L -f -o ffmpeg.zip https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip || exit /b 1
if exist ffmpeg_tmp rmdir /s /q ffmpeg_tmp
mkdir ffmpeg_tmp
tar -xf ffmpeg.zip -C ffmpeg_tmp || exit /b 1
if exist ffmpeg rmdir /s /q ffmpeg
for /d %%d in (ffmpeg_tmp\ffmpeg-*) do move "%%d" ffmpeg >nul
rmdir /s /q ffmpeg_tmp
del ffmpeg.zip
if not exist ffmpeg\bin\ffmpeg.exe (echo FFmpeg non installe. & exit /b 1)
echo FFmpeg installe.
exit /b 0

:rafraichir_path
for /f "usebackq delims=" %%p in (`powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')"`) do set "PATH=%%p"
exit /b 0

:erreur
echo.
echo ERREUR : installation interrompue. Lire le message ci-dessus.
echo Faire une photo de l'ecran pour le depannage.
pause
exit /b 1

:fin
pause
endlocal
