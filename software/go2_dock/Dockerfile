# Contêiner do estacionamento (go2_dock). Roda no Jetson Orin do Go2 EDU.
# Base ROS 2 Foxy: mesma distribuição da stack de navegação, para integrar depois.
FROM ros:foxy-ros-base

# O repositório apt do ROS Foxy (fim de suporte) pode falhar no "apt-get update".
# Aqui só precisamos de pacotes do Ubuntu, então ele sai da lista de fontes.
RUN rm -f /etc/apt/sources.list.d/ros*.list \
 && apt-get update && apt-get install -y --no-install-recommends \
      python3-pip python3-gi gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base-1.0 \
      gstreamer1.0-tools gstreamer1.0-plugins-base gstreamer1.0-plugins-good \
      gstreamer1.0-plugins-bad gstreamer1.0-libav \
 && rm -rf /var/lib/apt/lists/*

RUN python3 -m pip install --no-cache-dir "numpy<1.25" "opencv-contrib-python-headless==4.10.0.84" pyyaml

# SDK oficial da Unitree (unitree_sdk2_python), para ler o estado e, mais tarde, mandar comandos ao Go2.
# Segue o README oficial: CycloneDDS 0.10.x compilado + cyclonedds==0.10.2 em Python.
# O SDK é instalado sem dependências (--no-deps) porque ele pede o opencv-python comum,
# que brigaria com o opencv-contrib-python-headless de cima.
RUN apt-get update && apt-get install -y --no-install-recommends git cmake build-essential \
 && rm -rf /var/lib/apt/lists/* \
 && git clone --depth 1 -b releases/0.10.x https://github.com/eclipse-cyclonedds/cyclonedds /opt/cyclonedds-src \
 && cmake -S /opt/cyclonedds-src -B /opt/cyclonedds-src/build -DCMAKE_INSTALL_PREFIX=/opt/cyclonedds -DBUILD_EXAMPLES=OFF -DBUILD_TESTING=OFF \
 && cmake --build /opt/cyclonedds-src/build --target install -j4 \
 && rm -rf /opt/cyclonedds-src
ENV CYCLONEDDS_HOME=/opt/cyclonedds LD_LIBRARY_PATH=/opt/cyclonedds/lib
RUN python3 -m pip install --no-cache-dir "cyclonedds==0.10.2" \
 && python3 -m pip install --no-cache-dir --no-deps "git+https://github.com/unitreerobotics/unitree_sdk2_python.git@814556d15970dd2ecf1c9984e845ca02ab07e206"

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/ws HOME=/tmp
# No aarch64, a libgomp que vem com o OpenCV ocupa o "static TLS" e o plugin libav do
# GStreamer (avdec_h264) deixa de carregar. Pré-carregar a libgomp do sistema resolve.
ENV LD_PRELOAD=/usr/lib/aarch64-linux-gnu/libgomp.so.1
WORKDIR /ws
