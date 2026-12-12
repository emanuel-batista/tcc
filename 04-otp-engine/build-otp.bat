@echo off
setlocal enabledelayedexpansion
title OpenTripPlanner (OTP) - Araraquara GTFS Pipeline
color 0B
echo =======================================================================
echo        OPENTRIPPLANNER (OTP) AUTOMATED BUILD - ARARAQUARA-SP
echo =======================================================================
echo.
echo Requisitos:
echo   * Java 17 ou superior instalado [digite 'java -version' para testar]
echo.

:: 1. Copiar GTFS Zip consolidado
echo [1/5] Verificando o feed GTFS consolidado araraquara-gtfs.zip...
if exist "araraquara-gtfs.zip" (
    echo      [OK] araraquara-gtfs.zip presente localmente.
) else if exist "..\03-gtfs-feed\araraquara-gtfs.zip" (
    copy "..\03-gtfs-feed\araraquara-gtfs.zip" "." >nul
    echo      [OK] araraquara-gtfs.zip copiado de ..\03-gtfs-feed\.
) else (
    echo      [ERRO] araraquara-gtfs.zip nao encontrado em ..\03-gtfs-feed\.
    echo      Certifique-se de executar o compilar_gtfs.py primeiro.
    pause
    exit /b 1
)

:: 2. Verificar/Baixar OpenStreetMap (OSM) PBF da regiao de Araraquara
echo.
echo [2/5] Verificando mapa OSM de Araraquara-SP...
if exist "araraquara.osm.pbf" (
    echo      [OK] araraquara.osm.pbf ja existe localmente.
) else if exist "araraquara.osm" (
    echo      [OK] araraquara.osm ja existe localmente.
) else (
    echo      [INFO] Baixando mapa OSM via Overpass API [bbox Araraquara]...
    curl -L -o araraquara.osm "https://overpass-api.de/api/map?bbox=-48.30,-21.90,-48.05,-21.65"
    if !ERRORLEVEL! NEQ 0 (
        echo      [ERRO] Falha ao baixar o mapa OSM via Overpass. Verifique sua conexao.
        pause
        exit /b 1
    )
    echo      [OK] araraquara.osm baixado com exito!
)

:: 3. Localizar ou baixar o JAR do OpenTripPlanner
echo.
echo [3/5] Verificando motor OpenTripPlanner...
set "OTP_JAR="
for %%f in (otp-*.jar) do (
    set "OTP_JAR=%%f"
)

if defined OTP_JAR (
    echo      [OK] Motor OTP encontrado: !OTP_JAR!
) else (
    echo      [INFO] Baixando otp-2.2.0-shaded.jar...
    curl -L -o otp-2.2.0-shaded.jar "https://repo1.maven.org/maven2/org/opentripplanner/otp/2.2.0/otp-2.2.0-shaded.jar"
    if !ERRORLEVEL! NEQ 0 (
        echo      [ERRO] Falha ao baixar o OTP Jar. Verifique sua conexao.
        pause
        exit /b 1
    )
    set "OTP_JAR=otp-2.2.0-shaded.jar"
    echo      [OK] !OTP_JAR! baixado com exito!
)

:: 4. Fazer build do grafo do roteador
echo.
echo [4/5] Deseja realizar o BUILD do grafo de roteamento?
echo       [Se e a primeira vez rodando ou se voce alterou o GTFS/OSM, digite 'S']
set /p opt_build="Fazer Build (S/N)? "
if /i "!opt_build!"=="S" (
    echo.
    echo      [INFO] Executando build do grafo [pode levar alguns minutos]...
    java -Xmx4G -jar "!OTP_JAR!" --build --save .
    if !ERRORLEVEL! NEQ 0 (
        echo      [ERRO] Falha no build do grafo pelo OTP. Verifique o Java instalado.
        pause
        exit /b 1
    )
    echo.
    echo      [OK] Grafo de roteamento OTP compilado e salvo com sucesso em graph.obj!
) else (
    echo      [OK] Pulando build do grafo, usando o cache anterior [graph.obj].
)

:: 5. Inicializar o servidor do OTP
echo.
echo [5/5] Inicializando servidor OpenTripPlanner...
echo      [OK] O servidor sera aberto em http://localhost:8080
echo      [OK] Interface Web [Leaflet]: http://localhost:8080/
echo      [OK] API GraphQL: http://localhost:8080/otp/routers/default/index/graphql
echo      [OK] Pressione Ctrl+C para encerrar o servidor.
echo.
java -Xmx4G -jar "!OTP_JAR!" --load .
pause
