FROM dustynv/ros:humble-ros-base-l4t-r32.7.1

ENV DEBIAN_FRONTEND=noninteractive
ENV ROS_SETUP=/opt/ros/humble/install/setup.bash

# 1. Refresh expired ROS apt GPG key and install Ubuntu Bionic dependencies
RUN apt-get update --allow-insecure-repositories || true && \
    apt-get install -y --no-install-recommends --allow-unauthenticated curl gnupg2 ca-certificates && \
    curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu bionic main" > /etc/apt/sources.list.d/ros2.list && \
    apt-get update && apt-get install -y --no-install-recommends \
      git \
      cmake \
      build-essential \
      gcc-8 \
      g++-8 \
      pkg-config \
      python3-colcon-common-extensions \
      python3-rosdep \
      python3-vcstool \
      python3-rosinstall-generator \
      python3-serial \
      python3-pyaudio \
      libusb-1.0-0-dev \
      libeigen3-dev \
      libboost-all-dev \
      libgeographic-dev \
      libceres-dev \
      libomp-dev \
      libpcap-dev \
      libsuitesparse-dev \
      libflann-dev \
      nlohmann-json-dev \
      libzmq3-dev \
      libgraphicsmagick++1-dev \
      uuid-dev \
      libtbb-dev \
      libcurl4-openssl-dev \
      qtbase5-dev \
      libncurses5-dev \
      file \
      usbutils \
      nano \
    && update-alternatives --install /usr/bin/gcc gcc /usr/bin/gcc-8 80 --slave /usr/bin/g++ g++ /usr/bin/g++-8 \
    && rm -rf /var/lib/apt/lists/*

# 2. Fetch ROS 2 Humble sources (keeping interactive_markers) + Slamtec rplidar_ros
WORKDIR /ros2_ws/src
RUN /bin/bash -c "source ${ROS_SETUP} && \
    export ROS_PACKAGE_PATH=\${AMENT_PREFIX_PATH} && \
    rosinstall_generator --rosdistro humble --deps --exclude RPP --tar \
      rmw_cyclonedds_cpp \
      robot_localization \
      slam_toolbox \
      navigation2 \
      xacro \
      compressed_image_transport \
      > /tmp/phase1.rosinstall && \
    vcs import --workers 2 . < /tmp/phase1.rosinstall && \
    rm -rf rviz resource_retriever ompl \
           navigation2/navigation2 navigation2/nav2_mppi_controller \
           navigation2/nav2_smac_planner navigation2/nav2_route \
           navigation2/nav2_rviz_plugins navigation2/nav2_system_tests && \
    git clone --depth 1 -b ros2 https://github.com/Slamtec/rplidar_ros.git"

# 3. Write exact verified headless slam_toolbox CMakeLists.txt, strip rviz_* from package.xml, and patch karto_sdk TBB
RUN sed -i '/rviz_/d' /ros2_ws/src/slam_toolbox/package.xml && \
    sed -i 's/find_package(TBB REQUIRED NO_CMAKE_PACKAGE_REGISTRY)/find_package(PkgConfig REQUIRED)\npkg_check_modules(TBB REQUIRED IMPORTED_TARGET tbb)/; s/TBB::tbb/PkgConfig::TBB/g' \
      /ros2_ws/src/slam_toolbox/lib/karto_sdk/CMakeLists.txt && \
    echo "Y21ha2VfbWluaW11bV9yZXF1aXJlZChWRVJTSU9OIDMuNSkKcHJvamVjdChzbGFtX3Rvb2xib3gpCgpzZXQoQ01BS0VfQlVJTERfVFlQRSBSZWxlYXNlKSAjTm9uZSwgRGVidWcsIFJlbGVhc2UsIFJlbFdpdGhEZWJJbmZvLCBNaW5TaXplUmVsCmlmKE5PVCBDTUFLRV9DWFhfU1RBTkRBUkQpCiAgc2V0KENNQUtFX0NYWF9TVEFOREFSRCAxNykKZW5kaWYoKQpjbWFrZV9wb2xpY3koU0VUIENNUDAwNzcgTkVXKQoKc2V0KENNQUtFX01PRFVMRV9QQVRIICR7Q01BS0VfTU9EVUxFX1BBVEh9ICIke0NNQUtFX0NVUlJFTlRfTElTVF9ESVJ9L0NNYWtlLyIpCmxpc3QoQVBQRU5EIENNQUtFX01PRFVMRV9QQVRIICR7Q01BS0VfQ1VSUkVOVF9MSVNUX0RJUn0vbGliL2thcnRvX3Nkay9jbWFrZSkKCmZpbmRfcGFja2FnZShhbWVudF9jbWFrZSBSRVFVSVJFRCkKZmluZF9wYWNrYWdlKGludGVyYWN0aXZlX21hcmtlcnMgUkVRVUlSRUQpCmZpbmRfcGFja2FnZShtZXNzYWdlX2ZpbHRlcnMgUkVRVUlSRUQpCmZpbmRfcGFja2FnZShuYXZfbXNncyBSRVFVSVJFRCkKZmluZF9wYWNrYWdlKHJjbGNwcCBSRVFVSVJFRCkKZmluZF9wYWNrYWdlKHNlbnNvcl9tc2dzIFJFUVVJUkVEKQpmaW5kX3BhY2thZ2UodGYyIFJFUVVJUkVEKQpmaW5kX3BhY2thZ2UodGYyX3JvcyBSRVFVSVJFRCkKZmluZF9wYWNrYWdlKHZpc3VhbGl6YXRpb25fbXNncyBSRVFVSVJFRCkKZmluZF9wYWNrYWdlKHBsdWdpbmxpYiBSRVFVSVJFRCkKZmluZF9wYWNrYWdlKHRmMl9nZW9tZXRyeV9tc2dzIFJFUVVJUkVEKQpmaW5kX3BhY2thZ2UodGYyX3NlbnNvcl9tc2dzIFJFUVVJUkVEKQpmaW5kX3BhY2thZ2Uoc3RkX21zZ3MgUkVRVUlSRUQpCmZpbmRfcGFja2FnZShzdGRfc3J2cyBSRVFVSVJFRCkKZmluZF9wYWNrYWdlKGJ1aWx0aW5faW50ZXJmYWNlcyBSRVFVSVJFRCkKZmluZF9wYWNrYWdlKHJvc2lkbF9kZWZhdWx0X2dlbmVyYXRvcnMgUkVRVUlSRUQpCmZpbmRfcGFja2FnZShRdDUgUkVRVUlSRUQgQ09NUE9ORU5UUyBDb3JlIEd1aSBXaWRnZXRzIFRlc3QgQ29uY3VycmVudCkKZmluZF9wYWNrYWdlKHJjbGNwcF9jb21wb25lbnRzIFJFUVVJUkVEKQoKI2thcnRvX3NkayBsaWIKc2V0KEJVSUxEX1NIQVJFRF9MSUJTIE9OKQphZGRfc3ViZGlyZWN0b3J5KGxpYi9rYXJ0b19zZGspCgpzZXQoQ01BS0VfSU5DTFVERV9DVVJSRU5UX0RJUiBPTikKCnNldChkZXBlbmRlbmNpZXMKICByY2xjcHAKICBtZXNzYWdlX2ZpbHRlcnMKICBuYXZfbXNncwogIHNlbnNvcl9tc2dzCiAgdGYyCiAgdGYyX3JvcwogIHZpc3VhbGl6YXRpb25fbXNncwogIHBsdWdpbmxpYgogIHRmMl9nZW9tZXRyeV9tc2dzCiAgdGYyX3NlbnNvcl9tc2dzCiAgc3RkX21zZ3MKICBzdGRfc3J2cwogIGJ1aWx0aW5faW50ZXJmYWNlcwogIFF0NQogIHJjbGNwcF9jb21wb25lbnRzCiAgaW50ZXJhY3RpdmVfbWFya2VycwopCgpzZXQobGlicmFyaWVzCiAgICB0b29sYm94X2NvbW1vbgogICAgY2VyZXNfc29sdmVyX3BsdWdpbgogICAgYXN5bmNfc2xhbV90b29sYm94CiAgICBzeW5jX3NsYW1fdG9vbGJveAogICAgbG9jYWxpemF0aW9uX3NsYW1fdG9vbGJveAogICAgbGlmZWxvbmdfc2xhbV90b29sYm94CiAgICBtYXBfYW5kX2xvY2FsaXphdGlvbl9zbGFtX3Rvb2xib3gKKQoKZmluZF9wYWNrYWdlKFBrZ0NvbmZpZyBSRVFVSVJFRCkKZmluZF9wYWNrYWdlKEVpZ2VuMyBSRVFVSVJFRCkKZmluZF9wYWNrYWdlKENIT0xNT0QgUkVRVUlSRUQpCmZpbmRfcGFja2FnZShDU3BhcnNlIFJFUVVJUkVEKQpmaW5kX3BhY2thZ2UoRzJPIFJFUVVJUkVEKQpmaW5kX3BhY2thZ2UoTEFQQUNLIFJFUVVJUkVEKQpmaW5kX3BhY2thZ2UoQ2VyZXMgUkVRVUlSRUQgQ09NUE9ORU5UUyBTdWl0ZVNwYXJzZSkKCnNldChDTUFLRV9JTkNMVURFX0NVUlJFTlRfRElSIE9OKQphZGRfZGVmaW5pdGlvbnMoLURRVF9OT19LRVlXT1JEUykKZmluZF9wYWNrYWdlKEJvb3N0IFJFUVVJUkVEIHN5c3RlbSBzZXJpYWxpemF0aW9uIGZpbGVzeXN0ZW0gdGhyZWFkKQoKaW5jbHVkZV9kaXJlY3RvcmllcyhpbmNsdWRlIGxpYi9rYXJ0b19zZGsvaW5jbHVkZQogICAgICAgICAgICAgICAgICAgICAgICAgICAgJHtFSUdFTjNfSU5DTFVERV9ESVJTfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgJHtDSE9MTU9EX0lOQ0xVREVfRElSfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgJHtCb29zdF9JTkNMVURFX0RJUlN9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAke1RCQl9JTkNMVURFX0RJUlN9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAke0NFUkVTX0lOQ0xVREVTfQopCgphZGRfZGVmaW5pdGlvbnMoJHtFSUdFTjNfREVGSU5JVElPTlN9KQoKcm9zaWRsX2dlbmVyYXRlX2ludGVyZmFjZXMoJHtQUk9KRUNUX05BTUV9CiAgc3J2L1BhdXNlLnNydgogIHNydi9DbGVhclF1ZXVlLnNydgogIHNydi9Ub2dnbGVJbnRlcmFjdGl2ZS5zcnYKICBzcnYvQ2xlYXIuc3J2CiAgc3J2L1NhdmVNYXAuc3J2CiAgc3J2L0xvb3BDbG9zdXJlLnNydgogIHNydi9NZXJnZU1hcHMuc3J2CiAgc3J2L0FkZFN1Ym1hcC5zcnYKICBzcnYvRGVzZXJpYWxpemVQb3NlR3JhcGguc3J2CiAgc3J2L1NlcmlhbGl6ZVBvc2VHcmFwaC5zcnYKICBERVBFTkRFTkNJRVMgYnVpbHRpbl9pbnRlcmZhY2VzIGdlb21ldHJ5X21zZ3Mgc3RkX21zZ3MgbmF2X21zZ3MgdmlzdWFsaXphdGlvbl9tc2dzCikKCgojIyMjIENlcmVzIFBsdWdpbgphZGRfbGlicmFyeShjZXJlc19zb2x2ZXJfcGx1Z2luIHNvbHZlcnMvY2VyZXNfc29sdmVyLmNwcCkKYW1lbnRfdGFyZ2V0X2RlcGVuZGVuY2llcyhjZXJlc19zb2x2ZXJfcGx1Z2luICR7ZGVwZW5kZW5jaWVzfSkKdGFyZ2V0X2xpbmtfbGlicmFyaWVzKGNlcmVzX3NvbHZlcl9wbHVnaW4gJHtDRVJFU19MSUJSQVJJRVN9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICR7Qm9vc3RfTElCUkFSSUVTfQogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAke1RCQl9MSUJSQVJJRVN9CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIGthcnRvU2xhbVRvb2xib3gKKQpyb3NpZGxfZ2V0X3R5cGVzdXBwb3J0X3RhcmdldChjcHBfdHlwZXN1cHBvcnRfdGFyZ2V0ICR7UFJPSkVDVF9OQU1FfSAicm9zaWRsX3R5cGVzdXBwb3J0X2NwcCIpCnRhcmdldF9saW5rX2xpYnJhcmllcyhjZXJlc19zb2x2ZXJfcGx1Z2luICIke2NwcF90eXBlc3VwcG9ydF90YXJnZXR9IikKCiMjIyMgVG9vbCBsaWIgZm9yIG1hcHBpbmcKYWRkX2xpYnJhcnkodG9vbGJveF9jb21tb24gc3JjL3NsYW1fdG9vbGJveF9jb21tb24uY3BwIHNyYy9tYXBfc2F2ZXIuY3BwIHNyYy9sb29wX2Nsb3N1cmVfYXNzaXN0YW50LmNwcCBzcmMvbGFzZXJfdXRpbHMuY3BwIHNyYy9zbGFtX21hcHBlci5jcHApCmFtZW50X3RhcmdldF9kZXBlbmRlbmNpZXModG9vbGJveF9jb21tb24KICAke2RlcGVuZGVuY2llc30KKQp0YXJnZXRfbGlua19saWJyYXJpZXModG9vbGJveF9jb21tb24ga2FydG9TbGFtVG9vbGJveCAke0Jvb3N0X0xJQlJBUklFU30pCnJvc2lkbF9nZXRfdHlwZXN1cHBvcnRfdGFyZ2V0KGNwcF90eXBlc3VwcG9ydF90YXJnZXQgJHtQUk9KRUNUX05BTUV9ICJyb3NpZGxfdHlwZXN1cHBvcnRfY3BwIikKdGFyZ2V0X2xpbmtfbGlicmFyaWVzKHRvb2xib3hfY29tbW9uICIke2NwcF90eXBlc3VwcG9ydF90YXJnZXR9IikKCiMjIyMgTWFwcGluZyBleGVjdXRpYmxlcwphZGRfbGlicmFyeShhc3luY19zbGFtX3Rvb2xib3ggc3JjL3NsYW1fdG9vbGJveF9hc3luYy5jcHApCnRhcmdldF9saW5rX2xpYnJhcmllcyhhc3luY19zbGFtX3Rvb2xib3ggdG9vbGJveF9jb21tb24ga2FydG9TbGFtVG9vbGJveCAke0Jvb3N0X0xJQlJBUklFU30pCmFkZF9leGVjdXRhYmxlKGFzeW5jX3NsYW1fdG9vbGJveF9ub2RlIHNyYy9zbGFtX3Rvb2xib3hfYXN5bmNfbm9kZS5jcHApCnRhcmdldF9saW5rX2xpYnJhcmllcyhhc3luY19zbGFtX3Rvb2xib3hfbm9kZSBhc3luY19zbGFtX3Rvb2xib3gpCgphZGRfbGlicmFyeShzeW5jX3NsYW1fdG9vbGJveCBzcmMvc2xhbV90b29sYm94X3N5bmMuY3BwKQp0YXJnZXRfbGlua19saWJyYXJpZXMoc3luY19zbGFtX3Rvb2xib3ggdG9vbGJveF9jb21tb24ga2FydG9TbGFtVG9vbGJveCAke0Jvb3N0X0xJQlJBUklFU30pCmFkZF9leGVjdXRhYmxlKHN5bmNfc2xhbV90b29sYm94X25vZGUgc3JjL3NsYW1fdG9vbGJveF9zeW5jX25vZGUuY3BwKQp0YXJnZXRfbGlua19saWJyYXJpZXMoc3luY19zbGFtX3Rvb2xib3hfbm9kZSBzeW5jX3NsYW1fdG9vbGJveCkKCmFkZF9saWJyYXJ5KGxvY2FsaXphdGlvbl9zbGFtX3Rvb2xib3ggc3JjL3NsYW1fdG9vbGJveF9sb2NhbGl6YXRpb24uY3BwKQp0YXJnZXRfbGlua19saWJyYXJpZXMobG9jYWxpemF0aW9uX3NsYW1fdG9vbGJveCB0b29sYm94X2NvbW1vbiBrYXJ0b1NsYW1Ub29sYm94ICR7Qm9vc3RfTElCUkFSSUVTfSkKYWRkX2V4ZWN1dGFibGUobG9jYWxpemF0aW9uX3NsYW1fdG9vbGJveF9ub2RlIHNyYy9zbGFtX3Rvb2xib3hfbG9jYWxpemF0aW9uX25vZGUuY3BwKQp0YXJnZXRfbGlua19saWJyYXJpZXMobG9jYWxpemF0aW9uX3NsYW1fdG9vbGJveF9ub2RlIGxvY2FsaXphdGlvbl9zbGFtX3Rvb2xib3gpCgphZGRfbGlicmFyeShsaWZlbG9uZ19zbGFtX3Rvb2xib3ggc3JjL2V4cGVyaW1lbnRhbC9zbGFtX3Rvb2xib3hfbGlmZWxvbmcuY3BwKQp0YXJnZXRfbGlua19saWJyYXJpZXMobGlmZWxvbmdfc2xhbV90b29sYm94IHRvb2xib3hfY29tbW9uIGthcnRvU2xhbVRvb2xib3ggJHtCb29zdF9MSUJSQVJJRVN9KQphZGRfZXhlY3V0YWJsZShsaWZlbG9uZ19zbGFtX3Rvb2xib3hfbm9kZSBzcmMvZXhwZXJpbWVudGFsL3NsYW1fdG9vbGJveF9saWZlbG9uZ19ub2RlLmNwcCkKdGFyZ2V0X2xpbmtfbGlicmFyaWVzKGxpZmVsb25nX3NsYW1fdG9vbGJveF9ub2RlIGxpZmVsb25nX3NsYW1fdG9vbGJveCkKCmFkZF9saWJyYXJ5KG1hcF9hbmRfbG9jYWxpemF0aW9uX3NsYW1fdG9vbGJveCBzcmMvZXhwZXJpbWVudGFsL3NsYW1fdG9vbGJveF9tYXBfYW5kX2xvY2FsaXphdGlvbi5jcHApCnRhcmdldF9saW5rX2xpYnJhcmllcyhtYXBfYW5kX2xvY2FsaXphdGlvbl9zbGFtX3Rvb2xib3ggbG9jYWxpemF0aW9uX3NsYW1fdG9vbGJveCB0b29sYm94X2NvbW1vbiBrYXJ0b1NsYW1Ub29sYm94ICR7Qm9vc3RfTElCUkFSSUVTfSkKYWRkX2V4ZWN1dGFibGUobWFwX2FuZF9sb2NhbGl6YXRpb25fc2xhbV90b29sYm94X25vZGUgc3JjL2V4cGVyaW1lbnRhbC9zbGFtX3Rvb2xib3hfbWFwX2FuZF9sb2NhbGl6YXRpb25fbm9kZS5jcHApCnRhcmdldF9saW5rX2xpYnJhcmllcyhtYXBfYW5kX2xvY2FsaXphdGlvbl9zbGFtX3Rvb2xib3hfbm9kZSBtYXBfYW5kX2xvY2FsaXphdGlvbl9zbGFtX3Rvb2xib3gpCgojIyMjIE1lcmdpbmcgbWFwcyB0b29sCmFkZF9leGVjdXRhYmxlKG1lcmdlX21hcHNfa2luZW1hdGljIHNyYy9tZXJnZV9tYXBzX2tpbmVtYXRpYy5jcHApCnRhcmdldF9saW5rX2xpYnJhcmllcyhtZXJnZV9tYXBzX2tpbmVtYXRpYyBrYXJ0b1NsYW1Ub29sYm94IHRvb2xib3hfY29tbW9uKQoKIyMjIyB0ZXN0aW5nCiNpZihCVUlMRF9URVNUSU5HKQojICBmaW5kX3BhY2thZ2UoYW1lbnRfY21ha2VfZ3Rlc3QgUkVRVUlSRUQpCiMgIGZpbmRfcGFja2FnZShhbWVudF9saW50X2F1dG8gUkVRVUlSRUQpCiMgIGFtZW50X2xpbnRfYXV0b19maW5kX3Rlc3RfZGVwZW5kZW5jaWVzKCkKIyAgaW5jbHVkZV9kaXJlY3Rvcmllcyh0ZXN0KQojICBhbWVudF9hZGRfZ3Rlc3QobGlmZWxvbmdfbWV0cmljc190ZXN0IHRlc3QvbGlmZWxvbmdfbWV0cmljc190ZXN0LmNwcCkKIyAgdGFyZ2V0X2xpbmtfbGlicmFyaWVzKGxpZmVsb25nX21ldHJpY3NfdGVzdCBsaWZlbG9uZ19zbGFtX3Rvb2xib3gpCiNlbmRpZigpCgpyY2xjcHBfY29tcG9uZW50c19yZWdpc3Rlcl9ub2Rlcyhhc3luY19zbGFtX3Rvb2xib3ggInNsYW1fdG9vbGJveDo6QXN5bmNocm9ub3VzU2xhbVRvb2xib3giKQpyY2xjcHBfY29tcG9uZW50c19yZWdpc3Rlcl9ub2RlcyhzeW5jX3NsYW1fdG9vbGJveCAic2xhbV90b29sYm94OjpTeW5jaHJvbm91c1NsYW1Ub29sYm94IikKcmNsY3BwX2NvbXBvbmVudHNfcmVnaXN0ZXJfbm9kZXMobG9jYWxpemF0aW9uX3NsYW1fdG9vbGJveCAic2xhbV90b29sYm94OjpMb2NhbGl6YXRpb25TbGFtVG9vbGJveCIpCnJjbGNwcF9jb21wb25lbnRzX3JlZ2lzdGVyX25vZGVzKGxpZmVsb25nX3NsYW1fdG9vbGJveCAic2xhbV90b29sYm94OjpMaWZlbG9uZ1NsYW1Ub29sYm94IikKcmNsY3BwX2NvbXBvbmVudHNfcmVnaXN0ZXJfbm9kZXMobWFwX2FuZF9sb2NhbGl6YXRpb25fc2xhbV90b29sYm94ICJzbGFtX3Rvb2xib3g6Ok1hcEFuZExvY2FsaXphdGlvblNsYW1Ub29sYm94IikKCiMjIyMgSW5zdGFsbAppbnN0YWxsKFRBUkdFVFMgYXN5bmNfc2xhbV90b29sYm94X25vZGUKICAgICAgICAgICAgICAgIHN5bmNfc2xhbV90b29sYm94X25vZGUKICAgICAgICAgICAgICAgIGxvY2FsaXphdGlvbl9zbGFtX3Rvb2xib3hfbm9kZQogICAgICAgICAgICAgICAgbWFwX2FuZF9sb2NhbGl6YXRpb25fc2xhbV90b29sYm94X25vZGUKICAgICAgICAgICAgICAgIG1lcmdlX21hcHNfa2luZW1hdGljCiAgICAgICAgICAgICAgICAke2xpYnJhcmllc30KICAgICAgICAgICAgICAgIGthcnRvU2xhbVRvb2xib3gKICBBUkNISVZFIERFU1RJTkFUSU9OIGxpYgogIExJQlJBUlkgREVTVElOQVRJT04gbGliCiAgUlVOVElNRSBERVNUSU5BVElPTiBsaWIvJHtQUk9KRUNUX05BTUV9CikKCgppbnN0YWxsKERJUkVDVE9SWSBpbmNsdWRlLwogIERFU1RJTkFUSU9OIGluY2x1ZGUKKQoKaW5zdGFsbChESVJFQ1RPUlkgbGF1bmNoCiAgREVTVElOQVRJT04gc2hhcmUvJHtQUk9KRUNUX05BTUV9CiAgUEFUVEVSTiAibGlmZWxvbmdfbGF1bmNoLnB5IiBFWENMVURFCikKCmluc3RhbGwoRElSRUNUT1JZIGNvbmZpZwogIERFU1RJTkFUSU9OIHNoYXJlLyR7UFJPSkVDVF9OQU1FfQopCgoKYW1lbnRfZXhwb3J0X2luY2x1ZGVfZGlyZWN0b3JpZXMoaW5jbHVkZSkKYW1lbnRfZXhwb3J0X2xpYnJhcmllcygke2xpYnJhcmllc30ga2FydG9TbGFtVG9vbGJveCkKYW1lbnRfZXhwb3J0X2RlcGVuZGVuY2llcygke2RlcGVuZGVuY2llc30pCmFtZW50X3BhY2thZ2UoKQo=" | base64 -d > /ros2_ws/src/slam_toolbox/CMakeLists.txt

# 4. Install remaining rosdep dependencies
WORKDIR /ros2_ws
RUN /bin/bash -c "source ${ROS_SETUP} && \
    export ROS_PACKAGE_PATH=\${AMENT_PREFIX_PATH} && \
    rosdep update && \
    apt-get update && \
    rosdep install --from-paths src --ignore-src -r -y --rosdistro humble \
      --skip-keys='console_bridge fastcdr fastrtps rti-connext-dds-6.0.1 urdfdom_headers python3-opencv geographiclib libgeographiclib-dev libxtensor-dev xsimd libnanoflann-dev ignition_math6_vendor nav2_rviz_plugins rviz_rendering rviz_common rviz_default_plugins libqt5-core libqt5-gui libqt5-opengl libqt5-widgets libqt5core5t64 libqt5gui5t64 libqt5opengl5t64 libqt5widgets5t64' && \
    rm -rf /var/lib/apt/lists/*"

# 5. Build slam_toolbox first (fast validation), then finish all remaining packages

RUN /bin/bash -c "source ${ROS_SETUP} && \
    colcon build --symlink-install --parallel-workers 4 --packages-up-to slam_toolbox \
      --cmake-args \
        -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_TESTING=OFF \
        -DCMAKE_C_COMPILER=gcc-8 \
        -DCMAKE_CXX_COMPILER=g++-8 && \
    colcon build --symlink-install --parallel-workers 4 \
      --cmake-args \
        -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_TESTING=OFF \
        -DCMAKE_C_COMPILER=gcc-8 \
        -DCMAKE_CXX_COMPILER=g++-8"

# 6. Configure default ROS 2 Humble & CycloneDDS environment
RUN echo "source /opt/ros/humble/install/setup.bash" >> /root/.bashrc && \
    echo "source /ros2_ws/install/setup.bash" >> /root/.bashrc && \
    echo "export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp" >> /root/.bashrc && \
    echo "export ROS_DOMAIN_ID=42" >> /root/.bashrc && \
    echo "export CYCLONEDDS_URI=file:///ros2_ws/cyclonedds.xml" >> /root/.bashrc

# 7. Audio CLI tools for ReSpeaker/speaker verification (arecord/aplay, sox)
RUN apt-get update && apt-get install -y --no-install-recommends \
      alsa-utils \
      sox \
    && rm -rf /var/lib/apt/lists/*

# 8. ReSpeaker control and TTS: pyusb for the mic array's USB control interface
#    (DOA, VAD, tuning parameters, firmware DFU with click), espeak-ng for /tts/say.
#    Separate layer so adding it doesn't rebuild the ROS workspace above.
RUN apt-get update && apt-get install -y --no-install-recommends \
      python3-usb \
      python3-click \
      espeak-ng \
    && rm -rf /var/lib/apt/lists/*

# 9. Default CycloneDDS config, last so editing it (e.g. a peer IP) doesn't
#    invalidate the cached workspace build. run_rover.sh mounts the live file
#    over this copy anyway.
COPY cyclonedds.xml /ros2_ws/cyclonedds.xml

CMD ["/bin/bash"]
