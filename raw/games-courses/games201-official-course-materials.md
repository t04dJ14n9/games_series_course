# GAMES201: 高级物理引擎实战指南 2020 — Official Course Materials

> Source: https://games-cn.org/games201/
> Collected: 2026-07-13
> Published: Unknown

This file preserves cleaned snapshots of the official course pages and a provenance list for every linked document discovered during collection.

## Source snapshot 1

Source URL: https://games-cn.org/games201/

<div class="post-inner group">

# GAMES201：高级物理引擎实战指南2020

by <span class="vcard author"> <span class="fn"><a href="https://games-cn.org/author/yuanqing/" rel="author" title="文章作者 yuanqing">yuanqing</a></span> </span> · <span class="published">2020年4月21日</span>

<div class="clear">

</div>

<div class="entry themeform">

<div class="entry-inner">

<img src="https://games-cn.org/wp-content/uploads/2020/04/GAMES201.png" class="alignnone size-full wp-image-5967" loading="lazy" srcset="https://games-cn.org/wp-content/uploads/2020/04/GAMES201.png 1123w, https://games-cn.org/wp-content/uploads/2020/04/GAMES201-198x300.png 198w, https://games-cn.org/wp-content/uploads/2020/04/GAMES201-768x1163.png 768w, https://games-cn.org/wp-content/uploads/2020/04/GAMES201-676x1024.png 676w" sizes="(max-width: 1123px) 100vw, 1123px" width="1123" height="1700" />

 

**课程简介：**

本课程将会介绍基于物理的动画（Physically based animation）的基础和前沿知识，从拉格朗日、欧拉、混合欧拉-拉格朗日三大视角，介绍刚体、布料、烟雾、液体、弹塑性体（雪、泥沙、果冻、橡皮泥等）的模拟。通过本课程的学习，配合Taichi编程语言的使用，同学们可以独立从零开始编写最先进的高性能影视级物理求解器，并且利用自己的渲染器生成自己的特效动画。

 

**<span class="md-plain">课程特色：</span>**

<span class="md-plain">1）注重实战，寓教于乐。提供的所有代码均可一键运行实现基础效果。课程结束后，同学们能够自己写出一个拿得出手的物理求解器。</span>

<span class="md-plain">2）注重思维模式的训练：现代物理引擎设计宏观上要考虑什么问题？如何进行设计决策的取舍？</span>

<span class="md-plain">3）介绍前沿知识，覆盖50余篇SIGGRAPH论文核心思想。充分掌握本课程的知识后，基本上就具备了复现部分近年SIGGRAPH物理模拟论文的技能，进入了计算机图形学科研的快车道。</span>

<span class="md-plain">4）难度有弹性，下接地气，上不封顶，各种基础的同学可以根据口味适量学习。</span>

 

**教师简介：**

胡渊鸣是麻省理工学院三年级博士生，研究方向是高性能编程语言、计算机图形学、物理仿真和计算摄影学，在SIGGRAPH/TOG/ICLR/NIPS/CVPR/ICRA发表论文十余篇。2017年本科毕业于清华大学姚班，博士阶段受到Facebook、Adobe、Snap等公司奖学金支持。他主导设计、开发Taichi编程语言及其优化编译器。

教师主页：<http://taichi.graphics/me>

 

**直播方式：**

GAMES直播间在线直播: [webinar.games-cn.org](http://webinar.games-cn.org)

 

**建议前置课程：**

高等数学、Python或任何一门程序设计语言

 

**<span class="md-plain">课程安排：</span>**

<span class="md-plain">共10节课，每周一次。2020年6月1日开始，安排在北京时间晚上8：30-9：30。</span>

 

**<span class="md-plain">课程作业：</span>**

<span class="md-plain">课程共有五次简单的编码练习和三个开放项目。自愿完成。开放项目可以1-3人组队。</span>

<span class="md-plain"> 开放项目以同学们自由发挥为主，同学们可以自己将代码分享到 </span><span class="md-link" spellcheck="false"><https://forum.taichi.graphics/></span><span class="md-plain"> 论坛进行讨论，互相切磋。每次我们会选择有代表性的几个项目会在下次上课展示、点评。课程最后会进行最终点评、线上颁奖。</span>

 

**课程大纲（暂定）：**

<span class="md-plain">【第一讲，6月1日】</span>

<span class="md-plain">导论</span>

–<span class="md-plain"> 基于物理的动画简介</span>

–<span class="md-plain"> Taichi（太极）编程语言简介</span>

–<span class="md-plain"> Taichi的自动并行化</span>

–<span class="md-plain"> Taichi程序的调试技巧</span>

–<span class="md-plain"> Taichi中面向数据的编程（Data-oriented programming, DOP）</span>

–<span class="md-plain"> Taichi中面向对象的编程（Object-oriented programming, OOP）</span>

–<span class="md-plain"> Taichi中的元编程（Metaprogramming, MP）</span>

–<span class="md-plain"> 课程与作业安排</span>

<span class="md-plain">（开放作业0：编写你自己的任意Taichi程序）</span>

<span class="md-plain">【第二讲，6月8日】</span>

<span class="md-plain">拉格朗日视角（1）</span>

–<span class="md-plain"> 弹簧质点系统（Mass-spring systems）：你的第一个物理模拟器</span>

–<span class="md-plain"> 布料模拟</span>

–<span class="md-plain"> 显式与隐式时间积分器（Explicit/implicit time integrators）</span>

–<span class="md-plain"> 光滑粒子流体动力学（Smoothed particle hydrodynamics）与基于位置的流体（Position-based fluids）</span>

–<span class="md-plain"> 体素化（Voxelization）: 从三角网格生成粒子</span>

–<span class="md-plain"> 快速邻居搜索（Neighborhood search）</span>

–<span class="md-plain"> 刚体模拟简介</span>

<span class="md-plain">【第三讲，6月15日】</span>

<span class="md-plain">拉格朗日视角（2）</span>

–<span class="md-plain"> 弱形式（weak form）与拉格朗日有限元模拟入门</span>

–<span class="md-plain"> 基于六面体网格（hexahedron grid）的拉格朗日有限元模拟</span>

–<span class="md-plain"> 基于四面体网格（tetrahedra mesh）的拉格朗日有限元模拟</span>

–<span class="md-plain"> 边界条件处理</span>

–<span class="md-plain"> 可逆（invertible）有限元法 </span>

–<span class="md-plain"> 隐式有限元求解器（Implicit FEM solvers）</span>

–<span class="md-plain"> 拓扑优化（Topology optimization）</span>

<span class="md-plain">【第四讲，6月22日】</span>

<span class="md-plain">欧拉视角（1）</span>

–<span class="md-plain"> 稳定流体与半拉格朗日输送（Stable fluids and Semi-Lagrangian advection）</span>

–<span class="md-plain"> Chorin式压力投影（Chorin-Style projection）</span>

–<span class="md-plain"> Staggered网格与零空间（nullspaces）</span>

–<span class="md-plain"> Krylov子空间求解器（Krylov-subspace solvers）</span>

–<span class="md-plain"> 用无矩阵（Matrix-free）Krylov子空间方法求解泊松方程（Poisson equations）</span>

–<span class="md-plain"> 预条件（Preconditioning）</span>

–<span class="md-plain"> 几何与代数多重网格方法（multigrid methods）</span>

<span class="md-plain">【第五讲，6月29日】</span>

<span class="md-plain">欧拉视角（2）与大规模物理效果渲染</span>

–<span class="md-plain"> 高级输送格式（Advanced advection schemes）</span>

–<span class="md-plain"> 有符号距离场与等势面（Signed-distance fields, level sets）</span>

–<span class="md-plain"> 用等势面方法实现自由表面（Free-surface）追踪（tracking）</span>

–<span class="md-plain"> 自由表面与高阶边界条件处理</span>

–<span class="md-plain"> 路径追踪（Path tracing）与球面追踪（Sphere tracing）</span>

–<span class="md-plain"> 运动模糊（Motion blur）</span>

–<span class="md-plain"> 行军立方体（Marching cubes）表面重建</span>

–<span class="md-plain"> 数字微分分析器（Digital differential analyzer，DDA）</span>

–<span class="md-plain"> 用数字微分分析器进行光线-粒子求交（DDA ray-particle intersection）</span>

–<span class="md-plain"> 体素渲染（Voxel rendering）</span>

–<span class="md-plain"> 体积渲染（Volumetric rendering）</span>

<span class="md-plain">（开放作业1：渲染你的模拟结果）</span>

<span class="md-plain">7月6日，空一周，实现开放作业1</span>

<span class="md-plain">7月11日，开放作业1截止，点评</span>

<span class="md-plain">【第六讲，7月13日】</span>

<span class="md-plain">混合欧拉-拉格朗日视角（1）</span>

–<span class="md-plain"> 开放作业1点评，公布优秀代码</span>

–<span class="md-plain"> 粒子-网格传输（Particle-grid transfers）</span>

–<span class="md-plain"> 粒子元胞法（Particle-in-Cell, PIC）</span>

–<span class="md-plain"> 流体隐粒子（Fluid Implicit Particles, FLIP）</span>

–<span class="md-plain"> 仿射粒子元胞法（Affine Particle-in-Cell, APIC）</span>

–<span class="md-plain"> 用FLIP与APIC进行流体模拟</span>

<span class="md-plain">（开放作业2开始，可以使用开放作业1的代码，自由实现一个物理引擎，并完成渲染）</span>

<span class="md-plain">【第七讲，7月20日】</span>

<span class="md-plain">混合欧拉-拉格朗日视角（2）</span>

–<span class="md-plain"> 物质点法（Material Point Method, MPM）基础</span>

–<span class="md-plain"> 本构模型（Constitutive models）</span>

–<span class="md-plain"> 移动最小二乘物质点法（Moving Least Squares MPM, MLS-MPM）</span>

–<span class="md-plain"> 物质点法中的拉格朗日力（Lagrangian forces in MPM）</span>

–<span class="md-plain"> MPM中的数值断裂（numeric fracture）与连续介质伤害力学（Continuum Damage Mechanics, CDM）</span>

<span class="md-plain">【第八讲，7月27日】</span>

<span class="md-plain">高性能计算与物理引擎</span>

–<span class="md-plain"> 现代处理器微结构（processor microarchitectures）</span>

–<span class="md-plain"> 内存层级（memory hierarchy）</span>

–<span class="md-plain"> 单线程性能调优</span>

–<span class="md-plain"> 并行编程与性能调优</span>

–<span class="md-plain"> 高性能GPU编程</span>

–<span class="md-plain"> MPM的性能优化</span>

<span class="md-plain">【第九讲，8月3日】</span>

<span class="md-plain">物理引擎中的稀疏数据结构与可微编程</span>

–<span class="md-plain"> 稀疏数据结构简介</span>

–<span class="md-plain"> 传统稀疏数据结构：OpenVDB</span>

–<span class="md-plain"> 用稀疏数据结构加速物质点法的模拟</span>

–<span class="md-plain"> 稀疏数据结构的调优</span>

–<span class="md-plain"> 可微编程与可微物理引擎</span>

–<span class="md-plain"> 利用可微编程从势能计算受力</span>

–<span class="md-plain"> 利用Checkpointing技巧节约内存</span>

–<span class="md-plain"> 实例：优化软体机器人控制器</span>

<span class="md-plain">8月10日空一次，大家完善自己的物理引擎（开放作业2）。</span>

<span class="md-plain">8月15日开放作业2 deadline。</span>

<span class="md-plain">【第十讲，8月17日】</span>

<span class="md-plain">总结</span>

–<span class="md-plain"> 课程回顾</span>

–<span class="md-plain"> 引擎项目最终点评、评奖</span>

–<span class="md-plain"> 基于物理的动画中的未解难题</span>

 

**助教征集：**

<span class="md-plain">助教主要工作为：</span>

– 在论坛答疑、筛选优秀编程作业 (2-3人，每节课开始之前教师会点评部分优秀作业)

-完善作业框架 (与课程相关的Taichi开发与维护) (2-3人)

助教有相关基础，如计算机图形学、计算物理、编译器、编程语言(PL)、连续介质力学、数值分析、高性能计算、熟练使用C++17/LLVM/Python、软件工程，之一即可。如有相关科研经历更佳。有导师的同学请征得导师同意。欢迎感兴趣的同学发送简历到 yuanming@mit.edu 我们会在五月中旬之前确定人选。

**鸣谢：**

本课程能够使用Taichi编程语言，很大程度上得益于Taichi社区成员的大力开发。在此感谢Taichi核心开发者们：

– 匡冶 Ye Kuang (k-ye)

– 彭于斌 Yubin Peng (archibate)

– 徐明宽 Mingkuan Xu (xumingkuan)

– Kenneth Lozes (KLozes)

<span class="s1">同时也欢迎对Taichi的开发感兴趣的同学直接加入我们：\[贡献者指南\]([<span class="s2">https://taichi.readthedocs.io/en/latest/contributor_guide.html</span>](https://taichi.readthedocs.io/en/latest/contributor_guide.html))</span>

 

<img src="https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-1024x197.png" class="alignnone wp-image-19809" loading="lazy" srcset="https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-1024x197.png 1024w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-300x58.png 300w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-768x148.png 768w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi.png 1043w" sizes="(max-width: 224px) 100vw, 224px" width="224" height="43" />

本课程的作业提交由[CES-Alpha](https://cn.ces-alpha.org/)提供。

</div>

<div class="clear">

</div>

</div>

</div>

## Source snapshot 2

Source URL: https://games-cn.org/games201-ppt-video/

<div class="entry themeform">

[课件汇总](https://forum.taichi.graphics/t/topic/272)

[视频链接](https://www.bilibili.com/video/BV1ZK411H7Hc/)

<div class="clear">

</div>

</div>

## Source snapshot 3

Source URL: https://yuanming.taichi.graphics/teaching/2020-games201/

<div class="article-container pt-3">

# (GAMES 201) Advanced Physics Engines 2020: A Hands-on Tutorial

<div class="article-metadata">

<span class="article-date">Last updated on Dec 19, 2020</span>

</div>

<div class="btn-links mb-3">

</div>

</div>

<div class="article-header article-container featured-image-wrapper mt-4 mb-4" style="max-width:720px;max-height:404px">

<div style="position:relative">

<img src="/teaching/2020-games201/featured_hu81be4970a04204097fb97b6d8c8be4cf_372117_720x0_resize_lanczos_2.png" class="featured-image" />

</div>

</div>

<div class="article-container">

<div class="article-style">

------------------------------------------------------------------------

## **Selected course projects 精选课程项目展示☯**

<table>
<colgroup>
<col style="width: 33%" />
<col style="width: 33%" />
<col style="width: 33%" />
</colgroup>
<thead>
<tr>
<th style="text-align: center;"></th>
<th style="text-align: center;"></th>
<th style="text-align: center;"></th>
</tr>
</thead>
<tbody>
<tr>
<td style="text-align: center;"><img src="gallery/taichimd.gif" width="256" /></td>
<td style="text-align: center;"><img src="gallery/cloth_lyd.gif" width="256" /></td>
<td style="text-align: center;"><img src="gallery/mlsmpm_lagrangian_bx2k.gif" width="256" /></td>
</tr>
<tr>
<td style="text-align: center;">GPU Molecular Dynamics using Taichi:<br />
<a href="https://github.com/victoriacity/taichimd" target="_blank" rel="noopener">TaichiMD</a><br />
by <a href="https://victoriacity.github.io/" target="_blank" rel="noopener">Andrew Sun</a><br />
from University of Minnesota</td>
<td style="text-align: center;">Taichi cloth sim: <a href="https://github.com/lyd405121/OpenClothPy" target="_blank" rel="noopener">OpenClothPy</a><br />
by <a href="https://github.com/lyd405121" target="_blank" rel="noopener">linyaodong</a><br />
from Zhejiang</td>
<td style="text-align: center;"><a href="https://forum.taichi.graphics/t/homework2-mpm-lagrangian-forces-mpm-99/1080" target="_blank" rel="noopener">MLS-MPM + Lagrangian forces</a><br />
by <a href="https://github.com/BillXu2000" target="_blank" rel="noopener">bx2k</a><br />
from Tsinghua University</td>
</tr>
<tr>
<td style="text-align: center;"><img src="gallery/lbm_karman.gif" width="256" /></td>
<td style="text-align: center;"><img src="gallery/FLIP_MGPCG.gif" width="256" /></td>
<td style="text-align: center;"><img src="gallery/SPH_Taichi.gif" width="256" /></td>
</tr>
<tr>
<td style="text-align: center;">2D LBM simulator: <a href="https://github.com/hietwll/LBM_Taichi" target="_blank" rel="noopener">LBM_Taichi</a><br />
by <a href="https://github.com/hietwll" target="_blank" rel="noopener">Zhuo Wang</a><br />
from Zhejiang University</td>
<td style="text-align: center;">FLIP+MGPCG: <a href="https://gitee.com/citadel2020/taichi_demos" target="_blank" rel="noopener">taichi_demos</a><br />
by citadel</td>
<td style="text-align: center;"><a href="https://github.com/erizmr/SPH_Taichi" target="_blank" rel="noopener">SPH_Taichi</a><br />
by <a href="https://github.com/erizmr" target="_blank" rel="noopener">Mingrui Zhang</a><br />
from Imperial College London</td>
</tr>
<tr>
<td style="text-align: center;"><img src="gallery/mlsmpm_sand_water.gif" width="256" /></td>
<td style="text-align: center;"><img src="gallery/wyl_pbd.gif" width="256" /></td>
<td style="text-align: center;"><img src="gallery/wyl_apic.gif" width="256" /></td>
</tr>
<tr>
<td style="text-align: center;"><a href="https://github.com/g1n0st/GAMES201/blob/master/hw2/sand_water_mpm.py" target="_blank" rel="noopener">MLS-MPM sand-water coupling</a><br />
by <a href="https://g1n0st.github.io/" target="_blank" rel="noopener">Chang Yu</a><br />
from <a href="https://en.uestc.edu.cn/" target="_blank" rel="noopener">UESTC</a></td>
<td style="text-align: center;"><a href="https://github.com/Wimacs/taichi_code/tree/master/hw2" target="_blank" rel="noopener">PBD game</a><br />
by <a href="https://github.com/Wimacs" target="_blank" rel="noopener">Yilong Wu</a><br />
from <a href="https://en.uestc.edu.cn/" target="_blank" rel="noopener">UESTC</a></td>
<td style="text-align: center;"><a href="https://github.com/Wimacs/taichi_code/tree/master/flip%26apic%26pic" target="_blank" rel="noopener">APIC/FLIP/PIC</a><br />
by <a href="https://github.com/Wimacs" target="_blank" rel="noopener">Yilong Wu</a><br />
from <a href="https://en.uestc.edu.cn/" target="_blank" rel="noopener">UESTC</a></td>
</tr>
</tbody>
</table>

**(More to be added. Feel free to email yuanming *at* mit.edu with a gif + code link to get yours shown here!)**

Teams that submit impressive course projects are awarded Taichi cups - we manufactured 80 Taichi cups and they are all mailed to students and course staff. Come back next year if you want one :-) <img src="taichicup.jpg" width="360" />

------------------------------------------------------------------------

### Topics 课程内容

Lagrangian/Eulerian/hybrid views; Mass-spring systems; Explicit/implicit time integrators; Smoothed particle hydrodynamics; Implicit FEM solvers; Chorin-Style projection; Krylov-subspace solvers; Multigrid preconditioning; Topology optimization; PIC/FLIP/APIC; Material Point Method; MLS-MPM; Plasticity; High-performance computing; Differentiable physical simulation.

### <a href="https://www.bilibili.com/video/BV1ZK411H7Hc" target="_blank" rel="noopener"><strong>Lecture recordings (Chinese) 课程录像 (汉语)</strong></a>

### Prerequisites 建议前置课程

Calculus, linear algebra, college physics, Python or any programming language. Basic numerical analysis and continuum mechanics are recommended but not required. 微积分、线性代数、Python或任何一门程序设计语言。基础数值分析和连续介质力学推荐但不必要。

### Schedule 授课时间

Weekly on Monday 8:30-10:00 Eastern time, July 1 2020 - August 17 2020.

共10节课，每周一次。2020年6月1日开始，时间为北京时间晚上8：30-10：00。

### Course projects 课程作业

We have three open projects for this course. 课程共有三个开放项目。自愿完成。开放项目可以1-3人组队。

开放项目以同学们自由发挥为主，同学们可以自己将代码分享到 <https://forum.taichi.graphics/> 论坛进行讨论，互相切磋。每次我们会选择有代表性的几个项目会在下次上课展示、点评。课程最后会进行最终点评、线上颁奖。

### Capacity and WeChat groups 容量与微信群

We welcome active online (given the pandemic) participation from up to 1,000 students.

- [WeChat group 1 (capacity 500/500, full)](wechat1.png)
- [WeChat group 2 (capacity 269/500)](wechat2.png)

### Teaching assistants 助教团队

- Yadi Cao 曹亚帝
- Xuanda Yang 杨玄达
- Xudong Feng 冯旭东
- Yu Peng 禹鹏
- Xiao Zhai 翟骁
- Yuchen Shi 史雨宸
- Yiming Xia 夏一鸣
- Yujie Yuan 袁宇杰

------------------------------------------------------------------------

## **Lectures, slides, and code**

### Lec 1 (June 1) Introduction 6月1日 导论

Topics:

- 基于物理的动画简介
- Taichi（太极）编程语言简介
- 课程与作业安排

Resources:

- <a href="https://github.com/taichi-dev/games201/releases/download/lec1/lec1-physics.pdf" target="_blank" rel="noopener">Course overview</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec1/lec1-taichi.pdf" target="_blank" rel="noopener">Slides (Taichi)</a> <a href="https://taichi.readthedocs.io/zh_CN/latest/" target="_blank" rel="noopener">Taichi中文文档</a> <a href="https://taichi.readthedocs.io/en/stable/" target="_blank" rel="noopener">Taichi documentation</a>

（开放作业0：编写你自己的任意Taichi程序）

### Lec 2 (June 8) Lagrangian view (1) 6月8日 拉格朗日视角 (1)

Topics:

- 弹簧质点系统（Mass-spring systems）：你的第一个物理模拟器
- 显式与隐式时间积分器（Explicit/implicit time integrators）
- 光滑粒子流体动力学（Smoothed particle hydrodynamics）
- 快速邻居搜索（Neighborhood search）

Resources:

- <a href="https://github.com/taichi-dev/games201/releases/download/lec2/lec2-figures.pdf" target="_blank" rel="noopener">Slides A</a> <a href="https://github.com/taichi-dev/games201/releases/download/lec2/lec2-math.pdf" target="_blank" rel="noopener">Slides B</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec2/demos.zip" target="_blank" rel="noopener">Code</a>
- <a href="https://interactivecomputergraphics.github.io/SPH-Tutorial/" target="_blank" rel="noopener">SPH tutorial (external)</a>

### Lec 3 (June 15) Lagrangian view (2) 6月8日 拉格朗日视角 (2)

Topics:

- 基于四面体网格（tetrahedral mesh）的拉格朗日有限元模拟
- 隐式有限元求解器（Implicit FEM solvers）
- 边界条件处理
- Taichi编程语言高级特性

Resources:

- <a href="https://github.com/taichi-dev/games201/releases/download/lec3/lec3-logistics.pdf" target="_blank" rel="noopener">Intro</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec3/lec3-elasticity.pdf" target="_blank" rel="noopener">Slides (Elasticity and FEM)</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec3/lec3-taichi.pdf" target="_blank" rel="noopener">Slides (Taichi)</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec3/demos.zip" target="_blank" rel="noopener">Code</a>

（开放作业1：实现任意隐式积分器: implicit mass-spring/FEM, PCI-SPH, MPS, …, 并进行显式时间积分器器与隐式时间积分器器对比）

### Lec 4 (June 22) Eulerian view 6月22日 欧拉视角

Topics:

- 稳定流体与半拉格朗日输送（Stable fluids and Semi-Lagrangian advection）
- Chorin式压力投影（Chorin-Style projection）
- Staggered网格与零空间（nullspaces）
- Krylov子空间求解器（Krylov-subspace solvers）与共轭梯度法 (Conjugate gradients)
- 用无矩阵（Matrix-free）Krylov子空间方法求解泊松方程（Poisson equations）
- 预条件（Preconditioning）
- 几何与代数多重网格方法（multigrid methods）

Resources:

- <a href="https://github.com/taichi-dev/games201/releases/download/lec4/lec4-logistics.pdf" target="_blank" rel="noopener">Intro</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec4/lec4-eulerian.pdf" target="_blank" rel="noopener">Slides (Eulerian view)</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec4/lec4-code.zip" target="_blank" rel="noopener">Code</a>

### Lec 5 (June 29) Fast multipole methods and vortex methods 6月29日 多体问题与涡方法

**Guest lecturer: <a href="https://zhxx1987.github.io/" target="_blank" rel="noopener">Xinxin Zhang</a>** **客座讲师: <a href="https://zhxx1987.github.io/" target="_blank" rel="noopener">张心欣</a>**

Topics:

- 多体问题以及他们与柏松方程的联系
- 涡方法的乐趣
- 从直观的角度引导同学认识几种不同的快速求和方法

Resources:

- Poisson方程与其快速解法：<a href="https://github.com/taichi-dev/games201/releases/download/lec5/lec5-fast-poisson.pptx" target="_blank" rel="noopener">[ppt格式]</a> <a href="https://github.com/taichi-dev/games201/releases/download/lec5/lec5-fast-poisson.pdf" target="_blank" rel="noopener">[pdf格式]</a>

- 相关材料：

  - <a href="https://math.nyu.edu/faculty/greengar/shortcourse_fmm.pdf" target="_blank" rel="noopener">A short course on fast multipole methods</a>
  - <a href="https://www.ima.umn.edu/materials/2010-2011/W1.10-14.11/10619/Barba_12jan2011.pdf" target="_blank" rel="noopener">The basis and perspectives of an exascale algorithm: our ExaFMM project</a>

- <a href="https://github.com/taichi-dev/games201/releases/download/lec5/vortex_leapfrogging.py" target="_blank" rel="noopener">简易Vortex方法演示代码</a> (Lec 4代码包中已包含)

7月11日，开放作业1截止，点评

Homework 2 (最终作业)

- 实现一个可交互的物理模拟器(2D)，或⽤⾼质量渲染可视化模拟结果(3D)，或进⾏性能优化
- 可以基于⾃己的或别人的Homework 1

### Lec 6 (July 13) FEM, linear elasticity, and topology optimization 7月13日 线性弹性有限元与拓扑优化

Topics:

- 弱形式（weak form）与有限元理论入门
- 基于六面体网格（hexahedral grid）的拉格朗日有限元模拟
- 拓扑优化（Topology optimization）

Resources:

- <a href="https://github.com/taichi-dev/games201/releases/download/lec6/lec6-logistics.pdf" target="_blank" rel="noopener">Intro</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec6/lec-6.pdf" target="_blank" rel="noopener">FEM and TopOpt Slides</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec6/topopt.zip" target="_blank" rel="noopener">TopOpt code</a>

### Lec 7 (July 20) Hybrid Eulerian-Lagrangian view (1) 7月20日 混合欧拉-拉格朗日视角 (1)

Topics:

- 粒子-网格传输（Particle-grid transfers）
- 粒子元胞法（Particle-in-Cell, PIC）
- 流体隐粒子（Fluid Implicit Particles, FLIP）
- 仿射粒子元胞法（Affine Particle-in-Cell, APIC）与多项式粒子元胞法(Polynomial Particle-in-Cell, PolyPIC)
- 用FLIP与APIC进行流体模拟
- 物质点法（Material Point Method, MPM）基础

Resources:

- <a href="https://github.com/taichi-dev/games201/releases/download/lec7/lec-7.pdf" target="_blank" rel="noopener">Slides</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec7/code.zip" target="_blank" rel="noopener">Code</a>

### Lec 8 (July 27) Hybrid Eulerian-Lagrangianw (2) vie 7月27日 混合欧拉-拉格朗日视角 (2)

Topics:

- 移动最小二乘物质点法（Moving Least Squares MPM, MLS-MPM）
- 本构模型（Constitutive models）
- 塑性 （Plasticity）
- 物质点法中的拉格朗日力（Lagrangian forces in MPM）

Resources:

- <a href="https://github.com/taichi-dev/games201/releases/download/lec8/lec8_logistics.pdf" target="_blank" rel="noopener">Intro</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec8/lec8_mpm.pdf" target="_blank" rel="noopener">MPM Slides</a>

### Lec 9 (August 3) High-performance computing and physics engines 8月3日 高性能计算与物理引擎

Topics:

- 现代处理器微结构（processor microarchitectures）
- 内存层级（memory hierarchy）
- 性能调优
- Taichi中的高级数据布局
- Taichi中的稀疏数据结构

Resources:

- <a href="https://github.com/taichi-dev/games201/releases/download/lec9/lec9.pdf" target="_blank" rel="noopener">Slides</a>
- <a href="https://github.com/taichi-dev/games201/releases/download/lec9/lec9-code.zip" target="_blank" rel="noopener">Code</a>

8月10日空一次，大家完善自己的物理引擎（开放作业2）。

8月15日开放作业2 deadline。

### Lec 10 (August 10) Summary 8月10日 大结局

Topics:

- 课程回顾
- 引擎项目最终点评、评奖
- 基于物理的动画中的未解难题

Resources:

- <a href="https://github.com/taichi-dev/games201/releases/download/lec10/lec-10.pdf" target="_blank" rel="noopener">Slides</a>

------------------------------------------------------------------------

## Legacy links 陈旧链接

- <a href="http://games-cn.org/games201/" target="_blank" rel="noopener">GAMES主页 (Chinese)</a>
- <a href="https://forum.taichi.graphics/t/topic/272" target="_blank" rel="noopener">Slides and code 课件下载 (讲义与代码)</a>
- <a href="http://webinar.games-cn.org" target="_blank" rel="noopener">Live broadcast 直播链接</a>

------------------------------------------------------------------------

## **Acknowledgments 鸣谢**

课程的顺利进行，离不开同学们的积极参与、助教们的鼎力相助、张心欣前辈的支持、GAMES社区提供平台，在此真诚感谢。

</div>

<div class="share-box" aria-hidden="true">

- <a href="https://twitter.com/intent/tweet?url=https://yuanming.taichi.graphics/teaching/2020-games201/&amp;text=%28GAMES%20201%29%20Advanced%20Physics%20Engines%202020:%20A%20Hands-on%20Tutorial" class="share-btn-twitter" target="_blank" rel="noopener"><em></em></a>
- <a href="https://www.facebook.com/sharer.php?u=https://yuanming.taichi.graphics/teaching/2020-games201/&amp;t=%28GAMES%20201%29%20Advanced%20Physics%20Engines%202020:%20A%20Hands-on%20Tutorial" class="share-btn-facebook" target="_blank" rel="noopener"><em></em></a>
- <a href="mailto:?subject=%28GAMES%20201%29%20Advanced%20Physics%20Engines%202020:%20A%20Hands-on%20Tutorial&amp;body=https://yuanming.taichi.graphics/teaching/2020-games201/" class="share-btn-email" target="_blank" rel="noopener"><em></em></a>
- <a href="https://www.linkedin.com/shareArticle?url=https://yuanming.taichi.graphics/teaching/2020-games201/&amp;title=%28GAMES%20201%29%20Advanced%20Physics%20Engines%202020:%20A%20Hands-on%20Tutorial" class="share-btn-linkedin" target="_blank" rel="noopener"><em></em></a>
- <a href="whatsapp://send?text=%28GAMES%20201%29%20Advanced%20Physics%20Engines%202020:%20A%20Hands-on%20Tutorial%20https://yuanming.taichi.graphics/teaching/2020-games201/" class="share-btn-whatsapp" target="_blank" rel="noopener"><em></em></a>
- <a href="https://service.weibo.com/share/share.php?url=https://yuanming.taichi.graphics/teaching/2020-games201/&amp;title=%28GAMES%20201%29%20Advanced%20Physics%20Engines%202020:%20A%20Hands-on%20Tutorial" class="share-btn-weibo" target="_blank" rel="noopener"><em></em></a>

</div>

<div class="media author-card content-widget-hr">

[<img src="/author/yuanming-hu/avatar_hucd97753ac30a1e0041360e5faf160e7f_29992_270x270_fill_q90_lanczos_center.jpg" class="avatar mr-3 avatar-circle" alt="Yuanming Hu" />](https://yuanming.taichi.graphics)

<div class="media-body">

##### [Yuanming Hu](https://yuanming.taichi.graphics)

Ph.D., MIT EECS

- <a href="https://scholar.google.com/citations?hl=en&amp;user=MEHV_tIAAAAJ" target="_blank" rel="noopener"><em></em></a>
- <a href="https://github.com/yuanming-hu" target="_blank" rel="noopener"><em></em></a>

</div>

</div>

</div>

## Downloaded and linked files

- [MLS-MPM sand-water coupling](https://github.com/g1n0st/GAMES201/blob/master/hw2/sand_water_mpm.py) — size unknown; failed: HTTPError: 404 Client Error: Not Found for url: https://github.com/g1n0st/GAMES201/blob/master/hw2/sand_water_mpm.py
- [Course overview](assets/games201/lec1-physics.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec1/lec1-physics.pdf) — 13.8 MiB
- [Slides (Taichi)](assets/games201/lec1-taichi.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec1/lec1-taichi.pdf) — 254.7 KiB
- [Slides](assets/games201/lec-10.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec10/lec-10.pdf) — 12.7 MiB
- [Code](assets/games201/demos.zip) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec2/demos.zip) — 4.2 KiB
- [Slides A](assets/games201/lec2-figures.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec2/lec2-figures.pdf) — 7.7 MiB
- [Slides B](assets/games201/lec2-math.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec2/lec2-math.pdf) — 335.0 KiB
- [Code](assets/games201/demos-efec0520.zip) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec3/demos.zip) — 30.0 KiB
- [Slides (Elasticity and FEM)](assets/games201/lec3-elasticity.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec3/lec3-elasticity.pdf) — 273.3 KiB
- [Intro](assets/games201/lec3-logistics.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec3/lec3-logistics.pdf) — 2.5 MiB
- [Slides (Taichi)](assets/games201/lec3-taichi.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec3/lec3-taichi.pdf) — 243.9 KiB
- [Code](assets/games201/lec4-code.zip) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec4/lec4-code.zip) — 3.0 KiB
- [Slides (Eulerian view)](assets/games201/lec4-eulerian.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec4/lec4-eulerian.pdf) — 801.7 KiB
- [Intro](assets/games201/lec4-logistics.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec4/lec4-logistics.pdf) — 4.5 MiB
- [[pdf格式]](assets/games201/lec5-fast-poisson.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec5/lec5-fast-poisson.pdf) — 2.0 MiB
- [[ppt格式]](assets/games201/lec5-fast-poisson.pptx) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec5/lec5-fast-poisson.pptx) — 13.0 MiB
- [简易Vortex方法演示代码](assets/games201/vortex_leapfrogging.py) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec5/vortex_leapfrogging.py) — 1.8 KiB
- [FEM and TopOpt Slides](assets/games201/lec-6.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec6/lec-6.pdf) — 822.0 KiB
- [Intro](assets/games201/lec6-logistics.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec6/lec6-logistics.pdf) — 1.3 MiB
- [TopOpt code](assets/games201/topopt.zip) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec6/topopt.zip) — 4.0 MiB
- [Code](assets/games201/code.zip) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec7/code.zip) — 2.4 KiB
- [Slides](assets/games201/lec-7.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec7/lec-7.pdf) — 13.7 MiB
- [Intro](assets/games201/lec8_logistics.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec8/lec8_logistics.pdf) — 3.5 MiB
- [MPM Slides](assets/games201/lec8_mpm.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec8/lec8_mpm.pdf) — 330.8 KiB
- [Code](assets/games201/lec9-code.zip) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec9/lec9-code.zip) — 4.4 KiB
- [Slides](assets/games201/lec9.pdf) — [original URL](https://github.com/taichi-dev/games201/releases/download/lec9/lec9.pdf) — 18.6 MiB
- [A short course on fast multipole methods](assets/games201/shortcourse_fmm.pdf) — [original URL](https://math.nyu.edu/faculty/greengar/shortcourse_fmm.pdf) — 260.8 KiB
- [The basis and perspectives of an exascale algorithm: our ExaFMM project](https://www.ima.umn.edu/materials/2010-2011/W1.10-14.11/10619/Barba_12jan2011.pdf) — size unknown; failed: SSLError: HTTPSConnectionPool(host='www.ima.umn.edu', port=443): Max retries exceeded with url: /materials/2010-2011/W1.10-14.11/10619/Barba_12jan2011.pdf (Caused by SSLError(SSLCertVerificationError(1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1081)')))

## Source repositories

- [Local source snapshot](assets/games201/repositories/games201/) — [upstream](https://github.com/taichi-dev/games201.git) — revision `0abe270cae648f830dab8e907c991fcd3a94c545`

## Video, code, homework, and external resource links

- **Resource:** [CES-Alpha](https://cn.ces-alpha.org/)
- **Resource:** [课件汇总](https://forum.taichi.graphics/t/topic/272)
- **Resource:** [taichi_demos](https://gitee.com/citadel2020/taichi_demos)
- **Resource:** [bx2k](https://github.com/BillXu2000)
- **Resource:** [Yilong Wu](https://github.com/Wimacs)
- **Resource:** [APIC/FLIP/PIC](https://github.com/Wimacs/taichi_code/tree/master/flip%26apic%26pic)
- **Resource:** [PBD game](https://github.com/Wimacs/taichi_code/tree/master/hw2)
- **Resource:** [Mingrui Zhang](https://github.com/erizmr)
- **Resource:** [SPH_Taichi](https://github.com/erizmr/SPH_Taichi)
- **Resource:** [Zhuo Wang](https://github.com/hietwll)
- **Resource:** [LBM_Taichi](https://github.com/hietwll/LBM_Taichi)
- **Resource:** [linyaodong](https://github.com/lyd405121)
- **Resource:** [OpenClothPy](https://github.com/lyd405121/OpenClothPy)
- **Resource:** [TaichiMD](https://github.com/victoriacity/taichimd)
- **Resource:** [https://github.com/yuanming-hu](https://github.com/yuanming-hu)
- **Video:** [Lecture recordings (Chinese) 课程录像 (汉语)](https://www.bilibili.com/video/BV1ZK411H7Hc)
- **Video:** [视频链接](https://www.bilibili.com/video/BV1ZK411H7Hc/)
