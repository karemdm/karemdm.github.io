UNIX = """git clone https://github.com/karemdm/directional-line-crossing-counter.git
cd directional-line-crossing-counter
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e ."""
PS = UNIX.replace("python3 -m venv", "python -m venv").replace("source .venv/bin/activate", ".venv\\Scripts\\Activate.ps1")
CMD = PS.replace(".venv\\Scripts\\Activate.ps1", ".venv\\Scripts\\activate.bat")
INSTALL = {"Linux / macOS": UNIX, "Windows · PowerShell": PS, "Windows · cmd": CMD}
REPLAY = ("line-counter --input samples/abbey_road_3min.mp4 --lines samples/abbey_road_lines.json --no-display "
          "--replay-tracks results/abbey_road_3min_tracks.jsonl --output outputs/abbey_road_replay.mp4 "
          "--save-counts outputs/abbey_road_counts.json")
DETECT = ("line-counter --input samples/abbey_road_3min.mp4 --lines samples/abbey_road_lines.json --no-display "
          "--imgsz 1920 --conf 0.15 --tracker configs/botsort_reid_static.yaml --frame-step 3 "
          "--output outputs/abbey_road_3min_counted.mp4")

PAGE = {
    "slug": "directional-line-crossing-counter",
    "title": "Directional Line Crossing Counter",
    "repo": "https://github.com/karemdm/directional-line-crossing-counter",
    "video": "demo.mp4",
    "poster": "poster.jpg",
    "stack": ["Python", "Ultralytics YOLO", "BoT-SORT / ByteTrack", "OpenCV", "NumPy", "Tkinter", "pytest"],
    "frames": ["step-1.jpg", "step-2.jpg", "step-3.jpg"],
    "en": {
        "summary": "Counts people and vehicles crossing lines you draw on a video, separated by direction (IN / OUT), with YOLO detection, BoT-SORT tracking and a strict segment-intersection test.",
        "meta": ["Video analytics", "CLI · Tkinter launcher", "AGPL-3.0"],
        "lede": "Draw one or more counting lines on the first frame of a video and get IN and OUT counts per line and per class. A track is counted only when its trajectory physically crosses the drawn segment, so objects passing beside the end of a line are ignored, and each track ID is counted once per line. The annotated video shows the counts in a side panel that never hides the scene, and a run can be replayed from saved tracks without running the detector again.",
        "video_alt": "Screen recording: the command is run in a console on the 90-second Shinjuku sample with its 12 saved counting lines, the preview window shows boxes crossing the colored lines while the side panel counts update, the console logs each counted crossing, and after Q it prints the final counts per line.",
        "video_caption": "The command line, the live preview with the counts panel and the console, run on the 90 s Shinjuku clip and its 12 saved lines from the repo's samples/ folder, processing every second frame. Recorded on Windows, processing sped up and stopped early with Q. Footage: public Shinjuku crossing live webcam (Tokyo).",
        "stats": [("IN / OUT", "counts per line and per class"), ("5", "default classes: people and vehicles"),
                  ("1×", "each track ID counted at most once per line"), ("0", "training needed")],
        "how_title": "From a drawn line to IN and OUT counts",
        "how_intro": "YOLO detects the objects in each frame and BoT-SORT gives every one a persistent ID. If face blurring is on, faces inside person boxes are blurred next. For each track the anchor is the bottom-center of its box, roughly where feet or wheels touch the ground, and the segment from the previous anchor to the current one is tested against every line. Only a real intersection counts, and the side of the line the anchor ends up on decides IN or OUT.",
        "pipeline_caption": "Processing pipeline, from the video frame to the counts",
        "pipeline": [("Video frame", ["every Nth frame", "with --frame-step"]),
                     ("YOLO", ["conf, imgsz, classes", "person, car, bus,", "motorcycle, truck"]),
                     ("BoT-SORT", ["persistent track IDs", "ReID configs for", "small people"]),
                     ("Face blur", ["optional", "inside person boxes", "best-effort"]),
                     ("Anchor + test", ["bottom-center point", "previous → current", "strict intersection"]),
                     ("IN / OUT", ["cross-product side", "once per ID per line", "side panel + video"])],
        "features": [("Strict crossing test", "The trajectory segment must intersect the drawn segment, not just its infinite line, so people walking past the end of a line are not counted."),
                     ("Direction from the click order", "IN is the move from the negative to the positive side of the directed line, so the order of the two clicks decides which way is IN."),
                     ("Replay without the detector", "--save-tracks keeps every track and --replay-tracks re-renders the video and the counts from that file, with any layout, without a GPU.")],
        "results_title": "Counts on a public webcam",
        "frames": ["Console: the command with the clip and its saved lines file", "Preview: boxes, colored lines with count badges and the side panel", "Console: final counts per line and class after stopping with Q"],
        "results_table": (["Line", "Person IN / OUT", "Other classes (IN / OUT)"],
                          [["Line_1", "9 / 14", "-"],
                           ["Line_2", "15 / 13", "-"],
                           ["Line_3", "6 / 6", "car 12 / 14, motorcycle 1 / 0, bus 1 / 0, truck 3 / 0"],
                           ["Line_4", "6 / 5", "-"]]),
        "results_note": "Final counts of the Abbey Road 3 min sample with its 4 lines, run with <code>--imgsz 1920 --conf 0.15 --tracker configs/botsort_reid_static.yaml --frame-step 3 --layout side</code>. The repo also keeps a 12-line Shinjuku run and a 90 s one. Counts depend on detection and tracking quality: people far from the camera are small and are easily missed, and ID switches can double count. Treat the numbers as an illustration of the method, not as ground truth.",
        "run_title": "Three steps to try it",
        "run": [("install", "", INSTALL), ("replay a saved run, no detector needed", REPLAY), ("run the detector on the sample", DETECT)],
        "decisions_title": "Why it is built this way",
        "decisions": [("Segments, not infinite lines", "Testing against an infinite line would count objects passing beside the end of the drawn line. The trajectory segment must physically intersect the drawn segment."),
                      ("Bottom-center anchor", "The foot or wheel point sits on the ground plane, so lines drawn on the floor or road are crossed at the moment the person or vehicle actually crosses."),
                      ("One count per track and line", "Each line remembers the track IDs it has already counted. An optional cooldown (--cooldown-frames) can absorb ID switches, but it is off by default because it can hide two real people crossing side by side."),
                      ("Built for small, distant people", "On a wide 1080p shot a larger --imgsz found almost twice as many people as a larger model did, so the docs and the ready-made tracker configs start there."),
                      ("A panel that hides nothing", "The counts go in a side panel next to the video; --layout overlay keeps the on-frame HUD. Frames are written as they are processed, so a run stopped early still leaves a playable video."),
                      ("Privacy is best-effort", "Optional face blurring only covers faces the detector finds inside person boxes, so the output should be reviewed before it is shared.")],
    },
    "pt": {
        "summary": "Conta pessoas e veículos que cruzam linhas desenhadas por você em um vídeo, separados por direção (IN / OUT), com detecção YOLO, tracking BoT-SORT e um teste estrito de interseção de segmentos.",
        "meta": ["Análise de vídeo", "CLI · launcher Tkinter", "AGPL-3.0"],
        "lede": "Desenhe uma ou mais linhas de contagem no primeiro frame de um vídeo e receba contagens de IN e OUT por linha e por classe. Um track só é contado quando sua trajetória cruza de fato o segmento desenhado, então objetos que passam ao lado da ponta de uma linha são ignorados, e cada ID de track é contado uma vez por linha. O vídeo anotado mostra as contagens em um painel lateral que nunca esconde a cena, e uma execução pode ser refeita a partir de tracks salvos sem rodar o detector de novo.",
        "video_alt": "Gravação de tela: o comando é executado num console sobre o clipe de exemplo de 90 segundos de Shinjuku com suas 12 linhas de contagem salvas, a janela de prévia mostra caixas cruzando as linhas coloridas enquanto as contagens do painel lateral aumentam, o console registra cada cruzamento contado e, depois do Q, imprime as contagens finais por linha.",
        "video_caption": "A linha de comando, a prévia ao vivo com o painel de contagens e o console, rodando no clipe de 90 s de Shinjuku e suas 12 linhas salvas da pasta samples/ do repositório, processando um frame a cada dois. Gravado no Windows, processamento acelerado e interrompido antes do fim com Q. Imagens: webcam pública ao vivo do cruzamento de Shinjuku (Tóquio).",
        "stats": [("IN / OUT", "contagens por linha e por classe"), ("5", "classes padrão: pessoas e veículos"),
                  ("1×", "cada ID de track contado no máximo uma vez por linha"), ("0", "treino necessário")],
        "how_title": "De uma linha desenhada a contagens de IN e OUT",
        "how_intro": "O YOLO detecta os objetos em cada frame e o BoT-SORT dá a cada um um ID persistente. Se o blur de rostos estiver ligado, os rostos dentro das caixas de pessoas são borrados em seguida. Para cada track, o ponto âncora é o centro da base da caixa, aproximadamente onde pés ou rodas tocam o chão, e o segmento do ponto anterior até o atual é testado contra todas as linhas. Só uma interseção real conta, e o lado da linha em que o ponto âncora termina decide IN ou OUT.",
        "pipeline_caption": "Pipeline de processamento, do frame do vídeo às contagens",
        "pipeline": [("Frame do vídeo", ["a cada N frames", "com --frame-step"]),
                     ("YOLO", ["conf, imgsz, classes", "person, car, bus,", "motorcycle, truck"]),
                     ("BoT-SORT", ["IDs de track fixos", "configs com ReID p/", "pessoas pequenas"]),
                     ("Blur de rostos", ["opcional", "dentro das caixas", "melhor esforço"]),
                     ("Âncora + teste", ["centro da base", "anterior → atual", "interseção estrita"]),
                     ("IN / OUT", ["produto vetorial", "1× por ID e linha", "painel + vídeo"])],
        "features": [("Teste de cruzamento estrito", "O segmento da trajetória precisa cruzar o segmento desenhado, e não só a reta infinita, então quem passa ao lado da ponta de uma linha não é contado."),
                     ("Direção pela ordem dos cliques", "IN é o movimento do lado negativo para o positivo da linha orientada, então a ordem dos dois cliques define qual sentido é IN."),
                     ("Replay sem o detector", "--save-tracks guarda todos os tracks e --replay-tracks refaz o vídeo e as contagens a partir desse arquivo, com qualquer layout e sem GPU.")],
        "results_title": "Contagens em uma webcam pública",
        "frames": ["Console: o comando com o clipe e seu arquivo de linhas salvo", "Prévia: caixas, linhas coloridas com badges de contagem e o painel lateral", "Console: contagens finais por linha e classe depois de parar com Q"],
        "results_table": (["Linha", "Pessoas IN / OUT", "Outras classes (IN / OUT)"],
                          [["Line_1", "9 / 14", "-"],
                           ["Line_2", "15 / 13", "-"],
                           ["Line_3", "6 / 6", "car 12 / 14, motorcycle 1 / 0, bus 1 / 0, truck 3 / 0"],
                           ["Line_4", "6 / 5", "-"]]),
        "results_note": "Contagens finais do clipe de Abbey Road de 3 min com suas 4 linhas, rodado com <code>--imgsz 1920 --conf 0.15 --tracker configs/botsort_reid_static.yaml --frame-step 3 --layout side</code>. O repositório também guarda uma execução de Shinjuku com 12 linhas e outra de 90 s. As contagens dependem da qualidade de detecção e tracking: pessoas longe da câmera são pequenas e escapam com facilidade, e trocas de ID podem contar em dobro. Trate os números como ilustração do método, não como verdade de referência.",
        "run_title": "Três passos para testar",
        "run": [("instalação", "", INSTALL), ("refazer uma execução salva, sem detector", REPLAY), ("rodar o detector no clipe de exemplo", DETECT)],
        "decisions_title": "Por que foi construído assim",
        "decisions": [("Segmentos, não retas infinitas", "Testar contra uma reta infinita contaria objetos que passam ao lado da ponta da linha desenhada. O segmento da trajetória precisa cruzar de fato o segmento desenhado."),
                      ("Âncora no centro da base", "O ponto do pé ou da roda fica no plano do chão, então linhas desenhadas no piso ou na rua são cruzadas no momento em que a pessoa ou o veículo realmente cruza."),
                      ("Uma contagem por track e linha", "Cada linha lembra os IDs de track que já contou. Um cooldown opcional (--cooldown-frames) pode absorver trocas de ID, mas vem desligado porque pode esconder duas pessoas reais cruzando lado a lado."),
                      ("Pensado para pessoas pequenas e distantes", "Num plano aberto 1080p, aumentar o --imgsz achou quase o dobro de pessoas que trocar por um modelo maior, então a documentação e as configs de tracker prontas começam por aí."),
                      ("Um painel que não esconde nada", "As contagens ficam em um painel lateral ao lado do vídeo; --layout overlay mantém o HUD sobre o frame. Os frames são gravados conforme são processados, então uma execução interrompida deixa um vídeo reproduzível."),
                      ("Privacidade em melhor esforço", "O blur de rostos opcional só cobre rostos que o detector encontra dentro das caixas de pessoas, então a saída deve ser revisada antes de ser compartilhada.")],
    },
}
