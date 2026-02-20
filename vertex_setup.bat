@echo off
chcp 65001 > nul
echo ============================================
echo  Vertex AI 이미지 생성기 - 초기 설정
echo ============================================
echo.

echo [1단계] google-genai 패키지 설치 중...
pip install google-genai pillow
echo.

echo [2단계] Google Cloud 인증
echo 브라우저가 열리면 GCP 계정으로 로그인하세요.
echo.
gcloud auth application-default login
echo.

echo ============================================
echo  설정 완료! 이제 아래 명령어로 실행하세요:
echo  python vertex_image_gen.py
echo ============================================
pause
