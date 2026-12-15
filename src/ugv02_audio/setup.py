import os
from glob import glob

from setuptools import setup

package_name = 'ugv02_audio'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hellraiserinchief',
    maintainer_email='hellraiserinchief@users.noreply.github.com',
    description='ReSpeaker DOA/VAD and text-to-speech for the UGV02 rover',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'ugv02_audio = ugv02_audio.audio_node:main',
            'respeaker_probe = ugv02_audio.respeaker_usb:main',
        ],
    },
)
