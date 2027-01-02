블록, 아이템, 몹 텍스처는 64×64 픽셀 PNG를 사용합니다.
블록은 blocks.py, 아이템은 items.py, 몹은 mob.py에 파일 경로를 등록합니다.
title_valley.png는 전체 화면용 배경이므로 원본 해상도를 사용합니다.

예시:
  textures/dirt.png        (기본 흙 60%, 아이콘과 떨어진 흙에도 사용)
  textures/dirt_pebbles.png (잔자갈이 섞인 흙 25%)
  textures/dirt_roots.png   (실뿌리가 섞인 흙 15%)
  textures/stone.png       (돌 - 모든 면 공용)
  textures/grass_top.png   (잔디 윗면)
  textures/grass_side.png          (기본 흙 위 잔디)
  textures/grass_side_pebbles.png  (잔자갈 흙 위 잔디)
  textures/grass_side_roots.png    (실뿌리 흙 위 잔디)

잔디 옆면과 아랫면의 무늬는 blocks.py의 SOIL_PATTERNS에서 짝을 이룹니다.
잔디 옆면 아래쪽 40픽셀은 해당 흙과 동일하게 유지합니다.

이미지가 없는 종류는 자동으로 누락 텍스처(체크무늬)로 대체되어 그려집니다.

[누락 텍스처 안내]
특정 블록/면의 이미지 파일이 없으면 이제 단색이 아니라
"누락 텍스처" 이미지로 대체됩니다.
- textures/missing.png 파일을 직접 만들어두면 그 이미지가 쓰이고,
- 없으면 자동으로 보라/검정 체크무늬가 생성되어 대신 쓰입니다.
