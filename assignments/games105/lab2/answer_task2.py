# 以下部分均为可更改部分

from answer_task1 import *
from pathlib import Path

class CharacterController():
    def __init__(self, controller) -> None:
        material = Path(__file__).resolve().parent / 'motion_material'
        self.motions = {
            'idle': BVHMotion(str(material / 'idle.bvh')),
            'walk': BVHMotion(str(material / 'walk_forward.bvh')),
            'run': BVHMotion(str(material / 'run_forward.bvh')),
        }
        self.controller = controller
        self.cur_root_pos = None
        self.cur_root_rot = None
        self.cur_frame = 0
        self.current_state = 'idle'
    
    def update_state(self, 
                     desired_pos_list, 
                     desired_rot_list,
                     desired_vel_list,
                     desired_avel_list,
                     current_gait
                     ):
        '''
        此接口会被用于获取新的期望状态
        Input: 平滑过的手柄输入,包含了现在(第0帧)和未来20,40,60,80,100帧的期望状态,以及一个额外输入的步态
        简单起见你可以先忽略步态输入,它是用来控制走路还是跑步的
            desired_pos_list: 期望位置, 6x3的矩阵, 每一行对应0，20，40...帧的期望位置(水平)， 期望位置可以用来拟合根节点位置也可以是质心位置或其他
            desired_rot_list: 期望旋转, 6x4的矩阵, 每一行对应0，20，40...帧的期望旋转(水平), 期望旋转可以用来拟合根节点旋转也可以是其他
            desired_vel_list: 期望速度, 6x3的矩阵, 每一行对应0，20，40...帧的期望速度(水平), 期望速度可以用来拟合根节点速度也可以是其他
            desired_avel_list: 期望角速度, 6x3的矩阵, 每一行对应0，20，40...帧的期望角速度(水平), 期望角速度可以用来拟合根节点角速度也可以是其他
        
        Output: 同作业一,输出下一帧的关节名字,关节位置,关节旋转
            joint_name: List[str], 代表了所有关节的名字
            joint_translation: np.ndarray，形状为(M, 3)的numpy数组，包含着所有关节的全局位置
            joint_orientation: np.ndarray，形状为(M, 4)的numpy数组，包含着所有关节的全局旋转(四元数)
        Tips:
            输出三者顺序需要对应
            controller 本身有一个move_speed属性,是形状(3,)的ndarray,
            分别对应着面朝向移动速度,侧向移动速度和向后移动速度.目前根据LAFAN的统计数据设为(1.75,1.5,1.25)
            如果和你的角色动作速度对不上,你可以在init或这里对属性进行修改
        '''
        desired_pos_list = np.asarray(desired_pos_list, dtype=float)
        desired_rot_list = np.asarray(desired_rot_list, dtype=float)
        desired_vel_list = np.asarray(desired_vel_list, dtype=float)
        if desired_pos_list.shape[0] == 0 or desired_rot_list.shape[0] == 0:
            raise ValueError('desired trajectory must contain the current state')

        speed = np.linalg.norm(desired_vel_list[0, [0, 2]])
        next_state = 'idle' if speed < 0.05 else ('run' if current_gait else 'walk')
        if next_state != self.current_state:
            # Preserve normalized gait phase when switching clips.
            old_length = self.motions[self.current_state].motion_length
            phase = (self.cur_frame % old_length) / old_length
            self.cur_frame = int(round(phase * self.motions[next_state].motion_length))
            self.current_state = next_state

        motion = self.motions[self.current_state]
        frame = self.cur_frame % motion.motion_length
        desired_facing = R.from_quat(desired_rot_list[0]).apply([0.0, 0.0, 1.0])
        aligned = motion.translation_and_rotation(
            frame,
            desired_pos_list[0, [0, 2]],
            desired_facing[[0, 2]],
        )
        all_translations, all_orientations = aligned.batch_forward_kinematics()
        joint_name = aligned.joint_name
        joint_translation = all_translations[frame]
        joint_orientation = all_orientations[frame]
        
        self.cur_root_pos = joint_translation[0]
        self.cur_root_rot = joint_orientation[0]
        self.cur_frame = (frame + 1) % motion.motion_length
        
        return joint_name, joint_translation, joint_orientation
    
    
    def sync_controller_and_character(self, controller, character_state):
        '''
        这一部分用于同步你的角色和手柄的状态
        更新后很有可能会出现手柄和角色的位置不一致，这里可以用于修正
        让手柄位置服从你的角色? 让角色位置服从手柄? 或者插值折中一下?
        需要你进行取舍
        Input: 手柄对象，角色状态
        手柄对象我们提供了set_pos和set_rot接口,输入分别是3维向量和四元数,会提取水平分量来设置手柄的位置和旋转
        角色状态实际上是一个tuple, (joint_name, joint_translation, joint_orientation),为你在update_state中返回的三个值
        你可以更新他们,并返回一个新的角色状态
        '''
        
        # 一个简单的例子，将手柄的位置与角色对齐
        controller.set_pos(self.cur_root_pos)
        controller.set_rot(self.cur_root_rot)
        
        return character_state
    # 你的其他代码,state matchine, motion matching, learning, etc.
