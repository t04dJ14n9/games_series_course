import numpy as np
import copy
from scipy.spatial.transform import Rotation as R
from scipy.spatial.transform import Slerp


def _normalize_quaternions(quaternions):
    quaternions = np.asarray(quaternions, dtype=float)
    norms = np.linalg.norm(quaternions, axis=-1, keepdims=True)
    if np.any(norms < 1e-12):
        raise ValueError('zero-length quaternion')
    return quaternions / norms


def _slerp_pairs(q0, q1, weight):
    """Vectorized shortest-arc SLERP for equally shaped quaternion arrays."""
    q0 = _normalize_quaternions(q0)
    q1 = _normalize_quaternions(q1)
    dot = np.sum(q0 * q1, axis=-1, keepdims=True)
    q1 = np.where(dot < 0.0, -q1, q1)
    dot = np.clip(np.abs(dot), 0.0, 1.0)
    weight = np.broadcast_to(np.asarray(weight, dtype=float), dot.shape)
    theta = np.arccos(dot)
    sin_theta = np.sin(theta)
    near = sin_theta < 1e-8
    safe_sin = np.where(near, 1.0, sin_theta)
    result = (
        np.sin((1.0 - weight) * theta) / safe_sin * q0
        + np.sin(weight * theta) / safe_sin * q1
    )
    linear = (1.0 - weight) * q0 + weight * q1
    return _normalize_quaternions(np.where(near, linear, result))


def _resample_positions(values, output_length):
    source_times = np.arange(values.shape[0], dtype=float)
    target_times = np.linspace(0.0, values.shape[0] - 1, output_length)
    lower = np.floor(target_times).astype(int)
    upper = np.minimum(lower + 1, values.shape[0] - 1)
    fraction = (target_times - lower)[:, None, None]
    return values[lower] * (1.0 - fraction) + values[upper] * fraction


def _resample_rotations(values, output_length):
    source_times = np.arange(values.shape[0], dtype=float)
    target_times = np.linspace(0.0, values.shape[0] - 1, output_length)
    result = np.empty((output_length, values.shape[1], 4), dtype=float)
    for joint in range(values.shape[1]):
        result[:, joint] = Slerp(
            source_times, R.from_quat(values[:, joint])
        )(target_times).as_quat()
    return result
# ------------- lab1里的代码 -------------#
def load_meta_data(bvh_path):
    with open(bvh_path, 'r') as f:
        channels = []
        joints = []
        joint_parents = []
        joint_offsets = []
        end_sites = []

        parent_stack = [None]
        for line in f:
            if 'ROOT' in line or 'JOINT' in line:
                joints.append(line.split()[-1])
                joint_parents.append(parent_stack[-1])
                channels.append('')
                joint_offsets.append([0, 0, 0])

            elif 'End Site' in line:
                end_sites.append(len(joints))
                joints.append(parent_stack[-1] + '_end')
                joint_parents.append(parent_stack[-1])
                channels.append('')
                joint_offsets.append([0, 0, 0])

            elif '{' in line:
                parent_stack.append(joints[-1])

            elif '}' in line:
                parent_stack.pop()

            elif 'OFFSET' in line:
                joint_offsets[-1] = np.array([float(x) for x in line.split()[-3:]]).reshape(1,3)

            elif 'CHANNELS' in line:
                trans_order = []
                rot_order = []
                for token in line.split():
                    if 'position' in token:
                        trans_order.append(token[0])

                    if 'rotation' in token:
                        rot_order.append(token[0])

                channels[-1] = ''.join(trans_order)+ ''.join(rot_order)

            elif 'Frame Time:' in line:
                break
        
    joint_parents = [-1]+ [joints.index(i) for i in joint_parents[1:]]
    channels = [len(i) for i in channels]
    return joints, joint_parents, channels, joint_offsets

def load_motion_data(bvh_path):
    with open(bvh_path, 'r') as f:
        lines = f.readlines()
        for i in range(len(lines)):
            if lines[i].startswith('Frame Time'):
                break
        motion_data = []
        for line in lines[i+1:]:
            data = [float(x) for x in line.split()]
            if len(data) == 0:
                break
            motion_data.append(np.array(data).reshape(1,-1))
        motion_data = np.concatenate(motion_data, axis=0)
    return motion_data

# ------------- 实现一个简易的BVH对象，进行数据处理 -------------#

'''
注释里统一N表示帧数，M表示关节数
position, rotation表示局部平移和旋转
translation, orientation表示全局平移和旋转
'''

class BVHMotion():
    def __init__(self, bvh_file_name = None) -> None:
        
        # 一些 meta data
        self.joint_name = []
        self.joint_channel = []
        self.joint_parent = []
        
        # 一些local数据, 对应bvh里的channel, XYZposition和 XYZrotation
        #! 这里我们把没有XYZ position的joint的position设置为offset, 从而进行统一
        self.joint_position = None # (N,M,3) 的ndarray, 局部平移
        self.joint_rotation = None # (N,M,4)的ndarray, 用四元数表示的局部旋转
        
        if bvh_file_name is not None:
            self.load_motion(bvh_file_name)
        pass
    
    #------------------- 一些辅助函数 ------------------- #
    def load_motion(self, bvh_file_path):
        '''
            读取bvh文件，初始化元数据和局部数据
        '''
        self.joint_name, self.joint_parent, self.joint_channel, joint_offset = \
            load_meta_data(bvh_file_path)
        
        motion_data = load_motion_data(bvh_file_path)

        # 把motion_data里的数据分配到joint_position和joint_rotation里
        self.joint_position = np.zeros((motion_data.shape[0], len(self.joint_name), 3))
        self.joint_rotation = np.zeros((motion_data.shape[0], len(self.joint_name), 4))
        self.joint_rotation[:,:,3] = 1.0 # 四元数的w分量默认为1
        
        cur_channel = 0
        for i in range(len(self.joint_name)):
            if self.joint_channel[i] == 0:
                self.joint_position[:,i,:] = joint_offset[i].reshape(1,3)
                continue   
            elif self.joint_channel[i] == 3:
                self.joint_position[:,i,:] = joint_offset[i].reshape(1,3)
                rotation = motion_data[:, cur_channel:cur_channel+3]
            elif self.joint_channel[i] == 6:
                self.joint_position[:, i, :] = motion_data[:, cur_channel:cur_channel+3]
                rotation = motion_data[:, cur_channel+3:cur_channel+6]
            self.joint_rotation[:, i, :] = R.from_euler('XYZ', rotation,degrees=True).as_quat()
            cur_channel += self.joint_channel[i]
        
        return

    def batch_forward_kinematics(self, joint_position = None, joint_rotation = None):
        '''
        利用自身的metadata进行批量前向运动学
        joint_position: (N,M,3)的ndarray, 局部平移
        joint_rotation: (N,M,4)的ndarray, 用四元数表示的局部旋转
        '''
        if joint_position is None:
            joint_position = self.joint_position
        if joint_rotation is None:
            joint_rotation = self.joint_rotation
        
        joint_translation = np.zeros_like(joint_position)
        joint_orientation = np.zeros_like(joint_rotation)
        joint_orientation[:,:,3] = 1.0 # 四元数的w分量默认为1
        
        # 一个小hack是root joint的parent是-1, 对应最后一个关节
        # 计算根节点时最后一个关节还未被计算，刚好是0偏移和单位朝向
        
        for i in range(len(self.joint_name)):
            pi = self.joint_parent[i]
            parent_orientation = R.from_quat(joint_orientation[:,pi,:]) 
            joint_translation[:, i, :] = joint_translation[:, pi, :] + \
                parent_orientation.apply(joint_position[:, i, :])
            joint_orientation[:, i, :] = (parent_orientation * R.from_quat(joint_rotation[:, i, :])).as_quat()
        return joint_translation, joint_orientation
    
    
    def adjust_joint_name(self, target_joint_name):
        '''
        调整关节顺序为target_joint_name
        '''
        idx = [self.joint_name.index(joint_name) for joint_name in target_joint_name]
        idx_inv = [target_joint_name.index(joint_name) for joint_name in self.joint_name]
        self.joint_name = [self.joint_name[i] for i in idx]
        self.joint_parent = [idx_inv[self.joint_parent[i]] for i in idx]
        self.joint_parent[0] = -1
        self.joint_channel = [self.joint_channel[i] for i in idx]
        self.joint_position = self.joint_position[:,idx,:]
        self.joint_rotation = self.joint_rotation[:,idx,:]
        pass
    
    def raw_copy(self):
        '''
        返回一个拷贝
        '''
        return copy.deepcopy(self)
    
    @property
    def motion_length(self):
        return self.joint_position.shape[0]
    
    
    def sub_sequence(self, start, end):
        '''
        返回一个子序列
        start: 开始帧
        end: 结束帧
        '''
        res = self.raw_copy()
        res.joint_position = res.joint_position[start:end,:,:]
        res.joint_rotation = res.joint_rotation[start:end,:,:]
        return res
    
    def append(self, other):
        '''
        在末尾添加另一个动作
        '''
        other = other.raw_copy()
        other.adjust_joint_name(self.joint_name)
        self.joint_position = np.concatenate((self.joint_position, other.joint_position), axis=0)
        self.joint_rotation = np.concatenate((self.joint_rotation, other.joint_rotation), axis=0)
        pass
    
    #--------------------- 你的任务 -------------------- #
    
    def decompose_rotation_with_yaxis(self, rotation):
        '''
        输入: rotation 形状为(4,)的ndarray, 四元数旋转
        输出: Ry, Rxz，分别为绕y轴的旋转和转轴在xz平面的旋转，并满足R = Ry * Rxz
        '''
        rotation = _normalize_quaternions(np.asarray(rotation, dtype=float))
        full_rotation = R.from_quat(rotation)
        facing = full_rotation.apply([0.0, 0.0, 1.0])
        horizontal = facing[[0, 2]]
        if np.linalg.norm(horizontal) < 1e-10:
            # A vertical forward vector leaves yaw ambiguous.  The projected
            # local x axis provides a stable, deterministic fallback.
            local_x = full_rotation.apply([1.0, 0.0, 0.0])
            horizontal = np.array([-local_x[2], local_x[0]])
        yaw = np.arctan2(horizontal[0], horizontal[1])
        Ry_rotation = R.from_rotvec(np.array([0.0, yaw, 0.0]))
        Rxz_rotation = Ry_rotation.inv() * full_rotation
        return Ry_rotation.as_quat(), Rxz_rotation.as_quat()
    
    # part 1
    def translation_and_rotation(self, frame_num, target_translation_xz, target_facing_direction_xz):
        '''
        计算出新的joint_position和joint_rotation
        使第frame_num帧的根节点平移为target_translation_xz, 水平面朝向为target_facing_direction_xz
        frame_num: int
        target_translation_xz: (2,)的ndarray
        target_faceing_direction_xz: (2,)的ndarray，表示水平朝向。你可以理解为原本的z轴被旋转到这个方向。
        Tips:
            主要是调整root节点的joint_position和joint_rotation
            frame_num可能是负数，遵循python的索引规则
            你需要完成并使用decompose_rotation_with_yaxis
            输入的target_facing_direction_xz的norm不一定是1
        '''
        
        res = self.raw_copy() # 拷贝一份，不要修改原始数据
        target_translation_xz = np.asarray(target_translation_xz, dtype=float)
        target_facing_direction_xz = np.asarray(target_facing_direction_xz, dtype=float)
        if target_translation_xz.shape != (2,):
            raise ValueError('target_translation_xz must have shape (2,)')
        facing_norm = np.linalg.norm(target_facing_direction_xz)
        if facing_norm < 1e-12:
            raise ValueError('target facing direction must be non-zero')

        current_yaw, _ = self.decompose_rotation_with_yaxis(
            res.joint_rotation[frame_num, 0]
        )
        target_direction = target_facing_direction_xz / facing_norm
        target_yaw = R.from_rotvec(
            np.array([0.0, np.arctan2(target_direction[0], target_direction[1]), 0.0])
        )
        yaw_delta = target_yaw * R.from_quat(current_yaw).inv()

        anchor = res.joint_position[frame_num, 0].copy()
        relative_root_positions = res.joint_position[:, 0] - anchor
        res.joint_position[:, 0] = yaw_delta.apply(relative_root_positions) + anchor
        offset = target_translation_xz - res.joint_position[frame_num, 0, [0,2]]
        res.joint_position[:, 0, 0] += offset[0]
        res.joint_position[:, 0, 2] += offset[1]
        res.joint_rotation[:, 0] = (
            yaw_delta * R.from_quat(res.joint_rotation[:, 0])
        ).as_quat()
        return res

# part2
def blend_two_motions(bvh_motion1, bvh_motion2, alpha):
    '''
    blend两个bvh动作
    假设两个动作的帧数分别为n1, n2
    alpha: 0~1之间的浮点数组，形状为(n3,)
    返回的动作应该有n3帧，第i帧由(1-alpha[i]) * bvh_motion1[j] + alpha[i] * bvh_motion2[k]得到
    i均匀地遍历0~n3-1的同时，j和k应该均匀地遍历0~n1-1和0~n2-1
    '''
    
    if len(alpha) == 0:
        raise ValueError('alpha must contain at least one sample')
    alpha = np.asarray(alpha, dtype=float)
    if alpha.ndim != 1 or np.any((alpha < 0.0) | (alpha > 1.0)):
        raise ValueError('alpha must be a one-dimensional array in [0, 1]')

    motion2 = bvh_motion2.raw_copy()
    motion2.adjust_joint_name(bvh_motion1.joint_name)
    res = bvh_motion1.raw_copy()
    res.joint_position = np.zeros((len(alpha), res.joint_position.shape[1], res.joint_position.shape[2]))
    res.joint_rotation = np.zeros((len(alpha), res.joint_rotation.shape[1], res.joint_rotation.shape[2]))
    res.joint_rotation[...,3] = 1.0

    position1 = _resample_positions(bvh_motion1.joint_position, len(alpha))
    position2 = _resample_positions(motion2.joint_position, len(alpha))
    rotation1 = _resample_rotations(bvh_motion1.joint_rotation, len(alpha))
    rotation2 = _resample_rotations(motion2.joint_rotation, len(alpha))
    weight = alpha[:, None, None]
    res.joint_position = position1 * (1.0 - weight) + position2 * weight
    res.joint_rotation = _slerp_pairs(rotation1, rotation2, weight)
    
    return res

# part3
def build_loop_motion(bvh_motion):
    '''
    将bvh动作变为循环动作
    由于比较复杂,作为福利,不用自己实现
    (当然你也可以自己实现试一下)
    推荐阅读 https://theorangeduck.com/
    Creating Looping Animations from Motion Capture
    '''
    res = bvh_motion.raw_copy()
    
    from smooth_utils import build_loop_motion
    return build_loop_motion(res)

# part4
def concatenate_two_motions(bvh_motion1, bvh_motion2, mix_frame1, mix_time):
    '''
    将两个bvh动作平滑地连接起来，mix_time表示用于混合的帧数
    混合开始时间是第一个动作的第mix_frame1帧
    虽然某些混合方法可能不需要mix_time，但是为了保证接口一致，我们还是保留这个参数
    Tips:
        你可能需要用到BVHMotion.sub_sequence 和 BVHMotion.append
    '''
    if not 0 <= mix_frame1 < bvh_motion1.motion_length:
        raise ValueError('mix_frame1 is outside the first motion')
    if mix_time < 1:
        raise ValueError('mix_time must be positive')

    first_translation, first_orientation = bvh_motion1.batch_forward_kinematics()
    target_position = first_translation[mix_frame1, 0, [0, 2]]
    target_facing = R.from_quat(first_orientation[mix_frame1, 0]).apply(
        [0.0, 0.0, 1.0]
    )[[0, 2]]
    aligned_second = bvh_motion2.translation_and_rotation(
        0, target_position, target_facing
    )
    aligned_second.adjust_joint_name(bvh_motion1.joint_name)

    available = min(
        mix_time,
        bvh_motion1.motion_length - mix_frame1,
        aligned_second.motion_length,
    )
    # Smoothstep has zero slope at both ends and prevents a velocity kink.
    phase = np.linspace(0.0, 1.0, available)
    alpha = phase * phase * (3.0 - 2.0 * phase)
    transition = blend_two_motions(
        bvh_motion1.sub_sequence(mix_frame1, mix_frame1 + available),
        aligned_second.sub_sequence(0, available),
        alpha,
    )

    res = bvh_motion1.sub_sequence(0, mix_frame1)
    res.append(transition)
    if available < aligned_second.motion_length:
        res.append(aligned_second.sub_sequence(available, aligned_second.motion_length))
    return res

