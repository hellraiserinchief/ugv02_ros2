import math
import os
import xml.etree.ElementTree as ET

import pytest

from ugv02_bringup.description import build_urdf, load_frames

FRAMES = os.path.join(os.path.dirname(__file__), '..', 'urdf', 'frames.yaml')


def tree(xml):
    root = ET.fromstring(xml.split('\n', 1)[1])   # skip the XML declaration
    links = [l.get('name') for l in root.findall('link')]
    joints = {j.find('child').get('link'): j for j in root.findall('joint')}
    return root, links, joints


def origin(joint):
    o = joint.find('origin')
    return ([float(v) for v in o.get('xyz').split()], [float(v) for v in o.get('rpy').split()])


def test_real_frames_build_a_single_tree():
    doc = load_frames(FRAMES)
    _root, links, joints = tree(build_urdf(doc))
    assert len(links) == len(set(links))
    for name in ('base_footprint', 'base_link', 'laser_frame', 'imu_link', 'respeaker_link',
                 'camera_link', 'camera_optical_frame', 'speaker_left_link', 'speaker_right_link'):
        assert name in links
    assert 'kinect_link' not in links
    # every link but the root has exactly one parent joint; the root is base_footprint
    assert set(joints) == set(links) - {'base_footprint'}
    for j in joints.values():
        assert j.get('type') == 'fixed'
        assert j.find('parent').get('link') in links


def test_values_come_from_the_yaml():
    doc = load_frames(FRAMES)
    _r, _l, joints = tree(build_urdf(doc))
    xyz, _ = origin(joints['base_link'])
    assert xyz == pytest.approx([0, 0, doc['deck_above_ground']])
    assert joints['laser_frame'].find('parent').get('link') == 'base_link'   # "deck" -> base_link
    xyz, rpy = origin(joints['laser_frame'])
    assert xyz == pytest.approx(doc['frames']['laser_frame']['xyz'])
    _xyz, rpy = origin(joints['camera_optical_frame'])
    assert rpy == pytest.approx([-math.pi / 2, 0, -math.pi / 2], abs=1e-5)


def test_kinect_optional():
    _r, links, _j = tree(build_urdf(load_frames(FRAMES), kinect=True))
    assert 'kinect_link' in links


def test_nested_parents_and_errors():
    doc = {'deck_above_ground': 0.08, 'frames': {
        'b': {'parent': 'a', 'xyz': [1, 0, 0]},
        'a': {'parent': 'deck', 'xyz': [0, 0, 1]}}}
    _r, links, joints = tree(build_urdf(doc))
    assert joints['b'].find('parent').get('link') == 'a'
    with pytest.raises(ValueError):
        build_urdf({'deck_above_ground': 0.08, 'frames': {'x': {'parent': 'nowhere'}}})
    with pytest.raises(ValueError):
        build_urdf({'deck_above_ground': 0.08, 'frames': {'x': {'xyz': [1, 2]}}})
    with pytest.raises(ValueError):
        build_urdf({'frames': {}})
