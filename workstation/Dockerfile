FROM docker.io/osrf/ros:humble-desktop

ENV DEBIAN_FRONTEND=noninteractive
ENV ROS_DISTRO=humble

RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-humble-rmw-cyclonedds-cpp \
    ros-humble-nav2-rviz-plugins \
    ros-humble-teleop-twist-keyboard \
    ros-humble-joy \
    ros-humble-compressed-image-transport \
    && rm -rf /var/lib/apt/lists/*

RUN echo "source /opt/ros/humble/setup.bash" >> /root/.bashrc && \
    echo "export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp" >> /root/.bashrc && \
    echo "export ROS_DOMAIN_ID=42" >> /root/.bashrc && \
    echo "export CYCLONEDDS_URI=file:///workstation/cyclonedds.xml" >> /root/.bashrc

CMD ["/bin/bash"]
