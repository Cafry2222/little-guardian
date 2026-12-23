개발 도구 설치 없이 Windows EXE 받기

중요: 이 프로젝트는 아직 완성된 EXE 바이너리를 포함하지 않습니다.
이 환경에서는 Windows용 EXE를 직접 실행/컴파일할 수 없어, GitHub의 Windows 빌드 서버에서 자동으로 EXE를 만들도록 설정했습니다.

한 번만 다음 작업이 필요합니다. PC에 Python이나 개발 도구를 설치할 필요는 없습니다.

1) GitHub 웹사이트에 로그인합니다.
2) New repository를 눌러 새 저장소를 만듭니다. 이름 예: little-guardian
3) 이 ZIP을 PC에서 압축 해제합니다.
4) 저장소 페이지에서 Add file > Upload files를 누릅니다.
5) 압축을 푼 폴더 안의 파일과 .github 폴더까지 모두 업로드하고 Commit changes를 누릅니다.
6) 저장소의 Actions 탭을 엽니다.
7) Build Windows EXE 작업을 선택하고 Run workflow를 누릅니다. (main 브랜치 선택)
8) 빌드가 끝나면 실행 결과 화면 아래 Artifacts에서 '꼬마수호대-Windows-EXE'를 다운로드합니다.
9) 다운로드한 ZIP을 풀고 꼬마수호대.exe를 더블클릭합니다.

이후 게임을 수정해 main 브랜치에 올리면 Windows EXE가 자동으로 다시 빌드됩니다.

참고: Windows에서 만든 EXE는 Windows 10/11 64비트용입니다. 처음 실행할 때 SmartScreen 경고가 뜰 수 있습니다.
