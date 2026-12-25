from setuptools import setup

package_name = 'ugv02_display'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hellraiserinchief',
    maintainer_email='hellraiserinchief@users.noreply.github.com',
    description='TX2 status OLED for the UGV02 rover',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'ugv02_status = ugv02_display.status_node:main',
        ],
    },
)
