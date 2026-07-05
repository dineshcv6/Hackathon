#!/usr/bin/env bash
# End-to-end Android Emulator setup on a FRESH Ubuntu machine.
set -e

echo "[1/8] Updating apt..."
sudo apt-get update -y

echo "[2/8] Installing base packages (jdk, unzip, wget, curl, jq, kvm)..."
sudo apt-get install -y openjdk-17-jdk unzip wget curl jq \
    qemu-kvm libvirt-daemon-system libvirt-clients bridge-utils \
    cpu-checker libglu1-mesa libpulse0 libnss3 libxcomposite1 libxcursor1 \
    libxi6 libxtst6 python3-venv python3-full 2>/dev/null || \
    sudo apt-get install -y openjdk-17-jdk unzip wget curl jq qemu-kvm \
    libvirt-daemon-system libvirt-clients bridge-utils cpu-checker \
    python3-venv python3-full

echo "[3/8] Adding current user to kvm group..."
sudo adduser "$USER" kvm || true
sudo chown "$USER" /dev/kvm || true

echo "[4/8] Preparing Android SDK folder..."
export ANDROID_HOME="$HOME/Android/Sdk"
mkdir -p "$ANDROID_HOME/cmdline-tools"

if [ ! -d "$ANDROID_HOME/cmdline-tools/latest" ]; then
  echo "[5/8] Downloading Android command-line tools..."
  cd /tmp
  wget -q https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip -O cmdline-tools.zip
  unzip -q -o cmdline-tools.zip -d "$ANDROID_HOME/cmdline-tools"
  mv "$ANDROID_HOME/cmdline-tools/cmdline-tools" "$ANDROID_HOME/cmdline-tools/latest"
  rm -f cmdline-tools.zip
else
  echo "[5/8] cmdline-tools already present, skipping."
fi

echo "[6/8] Exporting ANDROID_HOME to ~/.bashrc..."
sed -i '/Android\/cmdline-tools/d' "$HOME/.bashrc" 2>/dev/null || true
if ! grep -q "Android/Sdk/cmdline-tools" "$HOME/.bashrc"; then
cat >> "$HOME/.bashrc" <<'EOF'

# --- Android SDK ---
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$PATH:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator"
EOF
fi

export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"

echo "[7/8] Accepting SDK licenses..."
yes | sdkmanager --sdk_root="$ANDROID_HOME" --licenses >/dev/null || true

echo "[8/8] Installing platform-tools, emulator, Android 33 platform + system image..."
sdkmanager --sdk_root="$ANDROID_HOME" \
    "platform-tools" "emulator" "platforms;android-33" \
    "system-images;android-33;google_apis;x86_64"

echo ""
echo "======================================================="
echo " Android SDK setup complete."
echo " Next:"
echo "   source ~/.bashrc"
echo "   python3 -m venv venv && source venv/bin/activate"
echo "   pip install -r requirements.txt"
echo "   ./run.sh"
echo "======================================================="
