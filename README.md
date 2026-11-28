# voca-audio2 — 0505.co.kr 단어장 녹음 음원 (2)

능률보카·워드마스터·주니어·그림어원 TOEIC 등 단어장 13권의 녹음. GitHub Pages로 공개.
0505 VOCA 1~4권은 voca-audio 저장소 (저장소 하나에 1GB 한도라 나눔).

- 강마다 3개: `<책>_uNN_en.mp3`(영어, Kokoro Heart) · `<책>_uNN_kr.mp3`(한국어 뜻, MeloTTS 한국어) · `<책>_uNN.json`(단어별 구간 초)
- `jobs/`에 강별 요청을 넣고 푸시하면 Actions(voca-tts.yml)가 녹음해 `audio/`에 바로 넣는다. 시간 한도에 걸리면 스스로 다시 실행.
- 요청은 home2 `_seoro_tools/voca_rec.py job <단어장.html> <이 저장소> all` 로 만든다. 단어장 쪽은 `voca_rec.py set-all <단어장.html> <이 저장소>`.
