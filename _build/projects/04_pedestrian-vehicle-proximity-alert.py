UNIX = """git clone https://github.com/karemdm/pedestrian-vehicle-proximity-alert.git
cd pedestrian-vehicle-proximity-alert
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e ."""
PS = UNIX.replace("python3 -m venv", "python -m venv").replace("source .venv/bin/activate", ".venv\\Scripts\\Activate.ps1")
CMD = PS.replace(".venv\\Scripts\\Activate.ps1", ".venv\\Scripts\\activate.bat")
INSTALL = {"Linux / macOS": UNIX, "Windows · PowerShell": PS, "Windows · cmd": CMD}
SETUP = "proximity-alert"
SAMPLE = "proximity-alert -i samples/abbey_road_25s.mp4 -o outputs/abbey_road.mp4 --model weights/yolo26m.pt --frame-step 2"
STRICT = ("proximity-alert -i samples/abbey_road_25s.mp4 -o outputs/result.mp4 --model weights/yolo26m.pt "
          "--depth-threshold 0.08 --time-window 2.0")

PAGE = {
    "slug": "pedestrian-vehicle-proximity-alert",
    "title": "Pedestrian-Vehicle Proximity Alert",
    "repo": "https://github.com/karemdm/pedestrian-vehicle-proximity-alert",
    "video": "demo.mp4",
    "poster": "poster.jpg",
    "stack": ["Python", "Ultralytics YOLO26", "Depth Anything V2", "Hugging Face Transformers", "PyTorch", "OpenCV", "Tkinter", "pytest"],
    "frames": ["step-1.jpg", "step-2.jpg", "step-3.jpg"],
    "en": {
        "summary": "Flags pedestrians that get close to cars, buses and trucks in a video, combining YOLO tracking with monocular relative depth, rider and occupant filtering, and a sliding time window.",
        "meta": ["Video analytics", "CLI · Tkinter setup window", "AGPL-3.0"],
        "lede": "A pedestrian can look close to a car in the image and still be far from it. This tool adds a second opinion from Depth Anything V2: a pedestrian is flagged only when a car, bus or truck passes both a 2D distance gate, scaled by the person's height, and a relative-depth gate. People riding bikes or sitting inside vehicles are filtered out first, and a short time window per track turns noisy frame-by-frame checks into a steady OK / ALERT state. It is a research prototype, not a safety system.",
        "video_alt": "Screen recording: the command is run in a console on the 25-second Abbey Road sample, the depth and YOLO models load, then the preview window shows pedestrians in green boxes next to passing cars in blue with the depth picture-in-picture until the clip ends, and the console lists the saved video.",
        "video_caption": "The command line, the live preview and the console, run on the whole 25 s Abbey Road clip from the repo's samples/ folder with the lighter shipped model, processing every second frame. Recorded on Windows; model loading is shortened and the processing is sped up so that it lasts as long as the clip. Footage: public Abbey Road crossing live webcam (London).",
        "stats": [("374 / 900", "frames with an alert in the Abbey Road example"), ("17", "alert groups in that example"),
                  ("2", "gates: 2D distance, then depth difference"), ("0", "training needed")],
        "how_title": "From a flat image to a close-or-not decision",
        "how_intro": "Every processed frame goes through two networks: Depth Anything V2 Small produces a relative depth map and an Ultralytics YOLO tracker finds and follows persons, bicycles, motorcycles, cars, buses and trucks. Riders and vehicle occupants are filtered out before any distance is measured. Each remaining pedestrian is then tested against every car, bus and truck, first in the image plane and then in depth, and a sliding window per track decides the state.",
        "pipeline_caption": "Processing pipeline, from the video frame to the annotated video",
        "pipeline": [("Video frame", ["every Nth frame", "with --frame-step"]),
                     ("YOLO + depth", ["yolo26x tracking", "Depth Anything V2", "Small, per frame"]),
                     ("People filter", ["rider: overlap ≥ 50 %", "occupant: ≥ 80 % + Δz", "remembered 2 s"]),
                     ("Two gates", ["2D: foot to box", "≤ 1.0 × height", "depth: Δz ≤ 0.12"]),
                     ("Time window", ["1 s of video time", "close ratio ≥ 50 %"]),
                     ("OK / ALERT", ["annotated video", "depth PiP"])],
        "features": [("Riders and occupants set aside", "A person overlapping a bicycle or motorcycle is a rider; a person mostly inside a car, bus or truck box and at its depth is an occupant. Both are remembered for 2 s, drawn in their own colors and never alert."),
                     ("Two-stage proximity gate", "First the 2D distance from the foot point to the closest point of the vehicle box, then the depth difference between the foot and that part of the vehicle. A person standing in front of a vehicle is separated by depth."),
                     ("Steady states", "A short sliding window per track keeps the alert on briefly after the contact ends, and a frame whose depth map is constant is skipped instead of alerting every pair.")],
        "results_title": "One annotated video, with the evidence on screen",
        "frames": ["Console: the run starts and loads the depth and YOLO models", "Preview: pedestrians in green, vehicles in blue, depth picture-in-picture", "Console: the clip is done and the output video is saved"],
        "results_note": "In the repo's 60 s Abbey Road example (<code>--model weights/yolo26m.pt --frame-step 2</code>), 374 of 900 frames have an alert, in 17 alert groups. A truck and a double-decker bus pass right next to the camera, partly out of frame, and are only detected in some of their frames, so their alerts are intermittent. The shipped 25 s sample runs the same command with a different result. There is no quantitative evaluation, and the depth is relative, not metric: this is a research prototype, not a certified safety system.",
        "run_title": "Four steps to try it",
        "run": [("install", "", INSTALL), ("open the setup window", SETUP), ("run on the sample clip", SAMPLE), ("stricter depth gate, longer window", STRICT)],
        "decisions_title": "Why it is built this way",
        "decisions": [("Depth as a second opinion", "Two people can overlap in the image while standing meters apart. Comparing relative depth at the foot with the depth of the nearest part of the vehicle removes many of those false pairs."),
                      ("Radius scaled by person height", "The 2D gate is 1.0 times the person's box height, a rough perspective proxy: the same rule works for people near and far from the camera."),
                      ("Filter before measuring", "Riders and occupants are excluded first, so a driver or a cyclist next to a car never counts as a pedestrian in danger."),
                      ("Time window instead of single frames", "The state comes from a sliding window per track, so a missed detection does not reset the ratio and an alert fades out instead of flickering."),
                      ("Relative, not metric depth", "Depth is normalized per frame, so --depth-threshold is scene-dependent; the Delta Z label on the video makes it easy to pick a value from known cases."),
                      ("Faster by skipping frames", "--frame-step N processes every Nth frame and writes the output at fps / N, so the video keeps its speed and the time window is still measured in seconds.")],
    },
    "pt": {
        "summary": "Sinaliza pedestres que chegam perto de carros, ônibus e caminhões em um vídeo, combinando tracking do YOLO com profundidade relativa monocular, filtro de ciclistas e ocupantes e uma janela de tempo deslizante.",
        "meta": ["Análise de vídeo", "CLI · janela de configuração Tkinter", "AGPL-3.0"],
        "lede": "Um pedestre pode parecer perto de um carro na imagem e ainda assim estar longe dele. Esta ferramenta pede uma segunda opinião ao Depth Anything V2: o pedestre só é sinalizado quando um carro, ônibus ou caminhão passa por um gate de distância 2D, proporcional à altura da pessoa, e por um gate de profundidade relativa. Quem está de bicicleta ou dentro de um veículo é filtrado antes, e uma janela de tempo curta por track transforma verificações ruidosas frame a frame em um estado OK / ALERT estável. É um protótipo de pesquisa, não um sistema de segurança.",
        "video_alt": "Gravação de tela: o comando é executado num console sobre o clipe de exemplo de 25 segundos de Abbey Road, os modelos de profundidade e YOLO carregam, depois a janela de prévia mostra pedestres em caixas verdes ao lado de carros passando em azul, com o picture-in-picture de profundidade, até o fim do clipe, e o console lista o vídeo salvo.",
        "video_caption": "A linha de comando, a prévia ao vivo e o console, rodando no clipe inteiro de 25 s de Abbey Road da pasta samples/ do repositório com o modelo mais leve incluído, processando um frame a cada dois. Gravado no Windows; o carregamento dos modelos foi encurtado e o processamento acelerado para durar o mesmo que o clipe. Imagens: webcam pública ao vivo da faixa de Abbey Road (Londres).",
        "stats": [("374 / 900", "frames com alerta no exemplo de Abbey Road"), ("17", "grupos de alerta nesse exemplo"),
                  ("2", "gates: distância 2D e depois diferença de profundidade"), ("0", "treino necessário")],
        "how_title": "De uma imagem plana a uma decisão perto ou longe",
        "how_intro": "Cada frame processado passa por duas redes: o Depth Anything V2 Small gera um mapa de profundidade relativa e um tracker do Ultralytics YOLO encontra e acompanha pessoas, bicicletas, motos, carros, ônibus e caminhões. Ciclistas e ocupantes de veículos são filtrados antes de qualquer distância ser medida. Cada pedestre restante é testado contra todo carro, ônibus e caminhão, primeiro no plano da imagem e depois em profundidade, e uma janela deslizante por track decide o estado.",
        "pipeline_caption": "Pipeline de processamento, do frame do vídeo ao vídeo anotado",
        "pipeline": [("Frame do vídeo", ["a cada N frames", "com --frame-step"]),
                     ("YOLO + depth", ["tracking yolo26x", "Depth Anything V2", "Small, por frame"]),
                     ("Filtro de pessoas", ["ciclista: ≥ 50 %", "ocupante: ≥ 80 % + Δz", "lembrado por 2 s"]),
                     ("Dois gates", ["2D: pé até a caixa", "≤ 1,0 × altura", "depth: Δz ≤ 0,12"]),
                     ("Janela de tempo", ["1 s de vídeo", "proporção ≥ 50 %"]),
                     ("OK / ALERT", ["vídeo anotado", "PiP de depth"])],
        "features": [("Ciclistas e ocupantes à parte", "Uma pessoa sobreposta a uma bicicleta ou moto é ciclista; uma pessoa quase toda dentro da caixa de um carro, ônibus ou caminhão e na profundidade dele é ocupante. Os dois são lembrados por 2 s, desenhados em cores próprias e nunca geram alerta."),
                     ("Gate de proximidade em dois estágios", "Primeiro a distância 2D do ponto do pé até o ponto mais próximo da caixa do veículo, depois a diferença de profundidade entre o pé e essa parte do veículo. Quem está na frente de um veículo é separado pela profundidade."),
                     ("Estados estáveis", "Uma janela deslizante curta por track mantém o alerta ligado por um instante depois do contato, e um frame cujo mapa de profundidade é constante é ignorado em vez de alertar todos os pares.")],
        "results_title": "Um vídeo anotado, com a evidência na tela",
        "frames": ["Console: a execução começa e carrega os modelos de profundidade e YOLO", "Prévia: pedestres em verde, veículos em azul, picture-in-picture de profundidade", "Console: o clipe termina e o vídeo de saída é salvo"],
        "results_note": "No exemplo de Abbey Road de 60 s do repositório (<code>--model weights/yolo26m.pt --frame-step 2</code>), 374 de 900 frames têm alerta, em 17 grupos de alerta. Um caminhão e um ônibus de dois andares passam rente à câmera, parcialmente fora da imagem, e só são detectados em parte dos frames, então seus alertas são intermitentes. O clipe de exemplo de 25 s incluído roda o mesmo comando com resultado diferente. Não há avaliação quantitativa, e a profundidade é relativa, não métrica: é um protótipo de pesquisa, não um sistema de segurança certificado.",
        "run_title": "Quatro passos para testar",
        "run": [("instalação", "", INSTALL), ("abrir a janela de configuração", SETUP), ("rodar no clipe de exemplo", SAMPLE), ("gate de profundidade mais rígido, janela maior", STRICT)],
        "decisions_title": "Por que foi construído assim",
        "decisions": [("Profundidade como segunda opinião", "Duas pessoas podem se sobrepor na imagem estando a metros de distância. Comparar a profundidade relativa no pé com a da parte mais próxima do veículo elimina muitos desses pares falsos."),
                      ("Raio proporcional à altura da pessoa", "O gate 2D vale 1,0 vez a altura da caixa da pessoa, um proxy grosseiro de perspectiva: a mesma regra serve para pessoas perto e longe da câmera."),
                      ("Filtrar antes de medir", "Ciclistas e ocupantes saem primeiro, então um motorista ou ciclista ao lado de um carro nunca conta como pedestre em risco."),
                      ("Janela de tempo em vez de frames isolados", "O estado vem de uma janela deslizante por track, então uma detecção perdida não zera a proporção e o alerta some aos poucos em vez de piscar."),
                      ("Profundidade relativa, não métrica", "A profundidade é normalizada por frame, então o --depth-threshold depende da cena; o rótulo Delta Z no vídeo facilita escolher um valor a partir de casos conhecidos."),
                      ("Mais rápido pulando frames", "--frame-step N processa um frame a cada N e grava a saída a fps / N, então o vídeo mantém a velocidade e a janela de tempo continua medida em segundos.")],
    },
}
