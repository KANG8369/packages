#!/usr/bin/env bash
set -e

WS_ROOT="${1:-}"
ROS_DISTRO="${2:-${ROS_DISTRO:-humble}}"

if [[ -z "$WS_ROOT" ]]; then
  echo "[build_ros2_ws.sh] ERROR: ws_root path is required."
  exit 2
fi

if [[ ! -d "$WS_ROOT/src" ]]; then
  echo "[build_ros2_ws.sh] ERROR: '$WS_ROOT/src' not found (invalid workspace)."
  exit 2
fi

ROS_SETUP="/opt/ros/${ROS_DISTRO}/setup.bash"
if [[ ! -f "$ROS_SETUP" ]]; then
  echo "[build_ros2_ws.sh] ERROR: ROS setup not found: $ROS_SETUP"
  exit 2
fi

LOG_DIR="${WS_ROOT}/build_logs"
mkdir -p "$LOG_DIR"
LOG_FILE="${LOG_DIR}/build.txt"

rm -rf "${WS_ROOT}/build" "${WS_ROOT}/log" "${WS_ROOT}/install"

echo "[build_ros2_ws.sh] Building workspace: $WS_ROOT" | tee "$LOG_FILE"
echo "[build_ros2_ws.sh] ROS_DISTRO: $ROS_DISTRO" | tee -a "$LOG_FILE"
echo "[build_ros2_ws.sh] Log: $LOG_FILE" | tee -a "$LOG_FILE"
echo "------------------------------------------------------------" | tee -a "$LOG_FILE"

unset COLCON_PREFIX_PATH AMENT_PREFIX_PATH CMAKE_PREFIX_PATH

# shellcheck disable=SC1090
source "$ROS_SETUP"

cd "$WS_ROOT"

COLCON_BIN="/usr/bin/colcon"
if [[ ! -x "$COLCON_BIN" ]]; then
  echo "[build_ros2_ws.sh] ERROR: $COLCON_BIN not found or not executable." | tee -a "$LOG_FILE"
  echo "  Try: sudo apt update && sudo apt install -y python3-colcon-common-extensions" | tee -a "$LOG_FILE"
  exit 2
fi

set +e
"$COLCON_BIN" build --symlink-install 2>&1 \
  | tee -a "$LOG_FILE" \
  | grep -vE '^\[[0-9]+\.[0-9]+s\] WARNING:colcon\.' \
  | grep -vE '^/home/.*PkgResourcesDeprecationWarning' \
  | grep -vE '^  warnings\.warn\('

BUILD_RC=${PIPESTATUS[0]}
set -e

echo "------------------------------------------------------------" | tee -a "$LOG_FILE"
if [[ $BUILD_RC -eq 0 ]]; then
  echo "[build_ros2_ws.sh] ✅ BUILD SUCCESS" | tee -a "$LOG_FILE"
  exit 0
else
  echo "[build_ros2_ws.sh] ❌ BUILD FAILED (exit=$BUILD_RC)" | tee -a "$LOG_FILE"
  exit $BUILD_RC
fi
