import os
from glob import glob

from setuptools import setup

package_name = 'ugv02_bringup'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'urdf'), glob('urdf/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hellraiserinchief',
    maintainer_email='hellraiserinchief@users.noreply.github.com',
    description='Bringup for the Waveshare UGV02 rover',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'ugv02_driver = ugv02_bringup.driver_node:main',
            'ugv02_power = ugv02_bringup.power_node:main',
            'ugv02_fan = ugv02_bringup.fan_node:main',
            'ugv02_urdf = ugv02_bringup.description:main',
            'fake_esp32 = ugv02_bringup.fake_esp32:main',
            'lidar_motor = ugv02_bringup.lidar_motor:main',
        ],
    },
)
