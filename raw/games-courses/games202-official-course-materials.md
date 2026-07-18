# GAMES202: 高质量实时渲染 — Official Course Materials

> Source: https://games-cn.org/games202/
> Collected: 2026-07-13
> Published: Unknown

This file preserves cleaned snapshots of the official course pages and a provenance list for every linked document discovered during collection.

## Source snapshot 1

Source URL: https://games-cn.org/games202/

<div class="entry themeform">

<img src="https://games-cn.org/wp-content/uploads/2021/03/GAMES202.png" class="alignnone size-full wp-image-7753" loading="lazy" srcset="https://games-cn.org/wp-content/uploads/2021/03/GAMES202.png 1123w, https://games-cn.org/wp-content/uploads/2021/03/GAMES202-182x300.png 182w, https://games-cn.org/wp-content/uploads/2021/03/GAMES202-768x1264.png 768w, https://games-cn.org/wp-content/uploads/2021/03/GAMES202-622x1024.png 622w" sizes="(max-width: 1123px) 100vw, 1123px" width="1123" height="1848" />

**课程简介：**

<span class="md-plain">本课程将全面地介绍现代实时渲染中的关键问题与解决方法。由于实时渲染 (\>30 FPS) 对速度要求极高，因此本课程的关注点将是在苛刻的时间限制下，人们如何打破速度与质量之间的权衡，同时保证实时的高速度与照片级的真实感。</span>

<span class="md-plain">本课程将以专题的形式呈现，课程内容会覆盖学术界与工业界的前沿内容，包括：（1）实时软阴影的渲染；（2）环境光照；（3）基于预计算或无预计算的全局光照；（4）基于物理的着色模型与方法；（5）实时光线追踪；（6）抗锯齿与超采样；以及一些常见的加速方式等等。</span>

<span class="md-plain">除了最新最全的内容之外，本课程与其它任何实时渲染的教程还有一个重要的区别，那就是本课程不会讲授任何与游戏引擎的使用相关的内容，并且不会特别强调具体的着色器实现技术，而主要讲授实时渲染背后的科学与知识。本课程的目标是在你学习完这门课的时候，你将有深厚的功底去开发一个属于你自己的实时渲染引擎。（你只需要一如既往地相信 GAMES 平台与闫令琪老师就好。）</span>

<span class="md-plain">具体课程内容请参见课程主页。</span>

**教师简介：**

<span class="md-plain md-expand">闫令琪，加州大学圣芭芭拉分校（UC Santa Barbara）助理教授（Assistant Professor）、博士生导师。闫令琪教授于2013年在清华大学获得学士学位，并于2018年在加州大学伯克利分校（UC Berkeley）获得博士学位。他的主要研究方向是真实感图形渲染（旧称绘制），具体请参考学术主页：</span><span class="md-link md-pair-s" spellcheck="false"><https://sites.cs.ucsb.edu/~lingqi/></span><span class="md-plain md-expand">。闫令琪教授目前的主要成就有：（1）在图形渲染领域，他保持着博士期间（5 年）以第一作者身份发表 7 篇 SIGGRAPH 系列论文的最高纪录（SIGGRAPH，SIGGRAPH Asia，ACM Transaction on Graphics）；（2）他的博士论文于 2019 年获得 SIGGRAPH 最佳博士论文奖，并得到官方盛赞“每章都可以作为一篇独立的博士论文”；（3）他的科研成果被直接应用于工业界，如影片《猩球崛起3：终极之战》与《狮子王2019》，以及与 NVIDIA 合作推动了实时光线追踪技术的产生。</span>

**直播方式：**

GAMES虎牙直播间 [webinar.games-cn.org](http://webinar.games-cn.org)

北京时间每周六、周二上午10:00-11:00，2021年3月13日起

**<span class="md-plain">课程QQ群：</span>**

650944958

**<span class="md-plain">课程主页：</span>**

<span class="md-link md-pair-s" spellcheck="false"><https://sites.cs.ucsb.edu/~lingqi/teaching/games202.html></span>

**<span class="md-plain">课程 BBS：</span>**

<https://games-cn.org/forums/forum/games202/>

**课程 PPT 和视频：**

<https://games-cn.org/games202-slidesandvideo/>

**课程作业：**

<http://smartchair.org/GAMES202>

**课程需求：**

<span class="md-plain">【必须】：GAMES101：现代计算机图形学入门</span>

<span class="md-plain">【非必须】：着色器编程基础（GLSL 或 HLSL 等等），课程开始时会快速回顾并提供训练用作业</span>

**<span class="md-plain">课程安排：</span>**

<span class="md-plain">【课时】：暂定 15 节课，每节一小时，每周两节</span>

<span class="md-plain">【作业（非必须）】：暂定 4-6 次小作业，1 次大作业，全部是编程任务，会提供基于 WebGL 的代码框架。作业不作强制要求，自愿完成</span>

<span class="md-plain">【考试】：无考试安排</span>

<span class="md-plain">【证书】：课程结束后，作业完成合格的同学们将会获得由 GAMES 平台颁发的结业证书</span>

<span class="md-plain">【其它】：中文授课，英文课件，采用直播互动形式，每课结束当天会放出录像</span>

**教材：**

<span class="md-plain">本课程是提高课程，因此绝大多数内容并不能从教科书中找到。相关文献资料等将会随课程进行发放给大家。</span>

<span class="md-plain">【非必须】：Tomas Akenine-Möller 等，”Real-Time Rendering”, 第三版或更高版本；</span> <span class="md-plain">John Kessenich 等，”OpenGL Programming Guide: The Official Guide to Learning OpenGL”（OpenGL 编程指南），第八版或更高版本；</span> <span class="md-plain">“Ray Tracing Gems”，”GPU Zen”，”GPU Pro”，”GPU Gems” 等等；</span>

*<span class="md-plain">再次强调，与 GAMES101 不同，这些教材与本课程的相关程度非常低，没有太大参考必要。</span>*

**课程大纲（暂定）：**

<span class="md-plain">【1】实时渲染概述</span>

<span class="md-plain">【2】回顾：渲染管线、着色语言、渲染方程、微积分基础</span>

<span class="md-plain">【3】实时阴影 1（shadow mapping，VSM，moment shadow maps）</span>

<span class="md-plain">【4】实时阴影 2（PCSS 与滤波基础，SDF shadows）</span>

<span class="md-plain">【5】实时环境光照（prefiltering，split sum）</span>

<span class="md-plain">【6】实时全局光照 1（屏幕空间：ambient occlusion，screen space ray tracing，RSM）</span>

<span class="md-plain">【7】实时全局光照 2（3D 空间：VPL，LPV，VXGI，RTXGI）</span>

<span class="md-plain">【8】实时全局光照 3（预计算：precomputed radiance transfer，light baking）</span>

<span class="md-plain">【9】实时高质量着色 1（表面模型：Disney principled BRDF，GGX；方法：LTC）</span>

<span class="md-plain">【10】实时高质量着色 2（散射模型：participating media；杂项：NPR）</span>

<span class="md-plain">【11】实时高质量着色 3（复杂模型：BSSRDF，hair，skin，etc.）</span>

<span class="md-plain">【12】实时光线追踪 1（backprojection，motion vector，joint bilateral filtering）</span>

<span class="md-plain">【13】实时光线追踪 2（temporal accumulation，denoising，SVGF，RAE）</span>

<span class="md-plain">【14】实时抗锯齿与超采样（TAA，SMAA，DLSS，etc.）</span>

<span class="md-plain">【15】实时渲染中常用的工业界技术（cascaded/tiled/deferred shading，particles，对游戏引擎的一些简单分析，etc.）</span>

 

<img src="https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-1024x197.png" class="alignnone wp-image-19809" loading="lazy" srcset="https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-1024x197.png 1024w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-300x58.png 300w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-768x148.png 768w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi.png 1043w" sizes="(max-width: 224px) 100vw, 224px" width="224" height="43" />

本课程的作业提交由[CES-Alpha](https://cn.ces-alpha.org/)提供。

 

<div class="clear">

</div>

</div>

## Source snapshot 2

Source URL: https://sites.cs.ucsb.edu/~lingqi/teaching/games202.html

<div class="container">

# GAMES202: 高质量实时渲染

#### 2021 年春季学期（在线直播）

------------------------------------------------------------------------

##### Important Announcement and Disclaimer

This course is not supported by any funding agencies in the United States and China. By making this course free to the public, the instructor is not getting paid by either the US or China. Using Chinese for instruction is partly for the convenience of the instructor, and partly aimed at widening the diversity of audiences, including Chinese-speaking Americans. An English version of this course is being worked out actively by the instructor.

------------------------------------------------------------------------

##### 课程介绍

<img src="../images/games202.jpg" class="img-responsive" style="width:100%;height:100%" />

<div class="row justify-content-md-center">

<div class="col-md-3 mb-3">

<span class="small">实时阴影/环境光照</span>

</div>

<div class="col-md-3 mb-3">

<span class="small">实时全局光照</span>

</div>

<div class="col-md-3 mb-3">

<span class="small">实时高质量着色</span>

</div>

<div class="col-md-3 mb-3">

<span class="small">实时光线追踪</span>

</div>

</div>

本课程将全面地介绍现代实时渲染中的关键问题与解决方法。由于实时渲染 (\>30 FPS) 对速度要求极高，因此本课程的关注点将是在苛刻的时间限制下，人们如何打破速度与质量之间的权衡，同时保证实时的高速度与照片级的真实感。

本课程将以专题的形式呈现，课程内容会覆盖学术界与工业界的前沿内容，包括：（1）实时软阴影的渲染；（2）环境光照；（3）基于预计算或无预计算的全局光照；（4）基于物理的着色模型与方法；（5）实时光线追踪；（6）抗锯齿与超采样；以及一些常见的加速方式等等。

除了最新最全的内容之外，本课程与其它任何实时渲染的教程还有一个重要的区别，那就是本课程不会讲授任何与游戏引擎的使用相关的内容，并且不会特别强调具体的着色器实现技术，而主要讲授实时渲染背后的科学与知识。本课程的目标是在你学习完这门课的时候，你将有深厚的功底去开发一个属于你自己的实时渲染引擎。

具体课程内容请参见课程大纲。

------------------------------------------------------------------------

##### 直播方式

GAMES 虎牙直播间 <a href="http://webinar.games-cn.org" target="_blank">webinar.games-cn.org</a>  
北京时间周二、周六上午 10 点到 11 点，2021 年 3 月 16 日开始

------------------------------------------------------------------------

##### 课程需求

【必须】：GAMES101 或其它计算机图形学入门课程；微积分  
【非必须】：着色器编程基础（GLSL 或 HLSL 等等），课程开始时会快速回顾并提供训练用作业

------------------------------------------------------------------------

##### 课时安排

【课时】：共安排 15 节课，每节一小时左右，每周两节  
【作业】：共 5 次小作业，1 次大作业，全部是编程任务，会提供代码框架。作业不作强制要求，自愿完成，并通过<a href="http://smartchair.org/GAMES202" target="_blank">课程作业系统</a>提交。  
【考试】：无考试安排  
【其它】：中文授课，英文课件，采用直播互动形式，以轻松愉快为主，每课结束当天会放出录像

------------------------------------------------------------------------

##### 教师及助教信息

教师：<a href="../index.html" target="_blank">闫令琪</a>  
邮箱：<a href="mailto:lingqi@cs.ucsb.edu" target="_top">lingqi@cs.ucsb.edu</a>

助教：万健洲  
邮箱：<a href="mailto:wanjianzhou@qq.com" target="_top">wanjianzhou@qq.com</a>

助教：周锦超  
邮箱：<a href="mailto:zhoujinchao@buaa.edu.cn" target="_top">zhoujinchao@buaa.edu.cn</a>

助教：邓俊辰  
邮箱：<a href="mailto:junchendeng@gmail.com" target="_top">junchendeng@gmail.com</a>

更多助教将根据课程需求持续从在线学生群体中招募

<a href="http://games-cn.org/forums/forum/games202/" target="_blank">课程讨论区 BBS</a>

，课程讨论 QQ 群：650944958

------------------------------------------------------------------------

##### 教材

【非必须】：Tomas Akenine-Möller 等，"Real-Time Rendering"，第四版

------------------------------------------------------------------------

##### 作业

本课程的所有作业都可以在<a href="http://games-cn.org/forums/topic/games202zuoyehuizong/" target="_blank">课程 BBS 作业发布页面</a>

找到。

------------------------------------------------------------------------

##### 课程大纲与讲义

以下是课程大纲，随着课程进行可能会有所变动。每节课后，课件将以 PDF 形式放出，课程录像会在 <a href="https://www.bilibili.com/video/BV1YK4y1T7yY" target="_blank">Bilibili 网站</a> 更新。

</div>

日期

主题

第 1 周

Mar 16

**实时渲染概述** \[<a href="resources/GAMES202_Lecture_01.pdf" target="_blank">课件</a>\]

Mar 20

**基础知识回顾**（渲染管线、着色语言、渲染方程、微积分基础） \[<a href="resources/GAMES202_Lecture_02.pdf" target="_blank">课件</a>\]  
<a href="resources/GAMES202_HW0.pdf" target="_blank">作业 0</a> 发布

第 2 周

Mar 23

**实时阴影 1**（shadow mapping，PCSS） \[<a href="resources/GAMES202_Lecture_03.pdf" target="_blank">课件</a>\]  
阅读材料：Randima Fernando, <a href="https://developer.download.nvidia.com/shaderlibrary/docs/shadow_PCSS.pdf" target="_blank">Percentage-Closer Soft Shadows</a>

Mar 27

**实时阴影 2**（VSSM，moment shadow maps，SDF shadows） \[<a href="resources/GAMES202_Lecture_04.pdf" target="_blank">课件</a>\]  
阅读材料：Yang et al., <a href="https://jankautz.com/publications/VSSM_PG2010.pdf" target="_blank">Variance Soft Shadow Mapping</a>, PG 2010  
<a href="resources/GAMES202_HW1.pdf" target="_blank">作业 1</a> 发布

第 3 周

Mar 30

**实时环境光照 1**（prefiltering，split sum） \[<a href="resources/GAMES202_Lecture_05.pdf" target="_blank">课件</a>\]  
阅读材料：<a href="https://docs.unrealengine.com/en-US/BuildingWorlds/LightingAndShadows/MeshDistanceFields/index.html" target="_blank">Mesh Distance Fields</a>，<a href="https://cdn2.unrealengine.com/Resources/files/2013SiggraphPresentationsNotes-26915738.pdf" target="_blank">Real Shading in Unreal Engine 4</a>

Apr 3

**实时环境光照 2**（预计算：precomputed radiance transfer） \[<a href="resources/GAMES202_Lecture_06.pdf" target="_blank">课件</a>\]  
阅读材料：Ravi Ramamoorthi, <a href="https://cseweb.ucsd.edu/~ravir/prtsurvey.pdf" target="_blank">Precomputation-Based Rendering</a>

第 4 周

Apr 17

**实时全局光照 1**（3D 空间：RSM） \[<a href="resources/GAMES202_Lecture_07.pdf" target="_blank">课件</a>\]  
阅读材料：Dachsbacher et al., <a href="https://users.soe.ucsc.edu/~pang/160/s13/proposal/mijallen/proposal/media/p203-dachsbacher.pdf" target="_blank">Reflective Shadow Maps</a>, I3D 2005  
<a href="resources/GAMES202_HW2.pdf" target="_blank">作业 2</a> 发布

第 5 周

Apr 24

**实时全局光照 2**（3D 空间：LPV，VXGI；屏幕空间：SSAO） \[<a href="resources/GAMES202_Lecture_08.pdf" target="_blank">课件</a>\]  
阅读材料：第 11.5 章（Diffuse Global Illumination）：第 11.5.7 节；第 11.3 章（Ambient Occlusion）：第 11.3.1 - 11.3.3，11.3.6 - 11.3.7 节；  
Anton Kaplanyan, <a href="http://advances.realtimerendering.com/s2009/Light_Propagation_Volumes.pdf" target="_blank">Light Propagation Volumes</a>, SIGGRAPH 2009 Course  
Crassin et al., <a href="https://research.nvidia.com/sites/default/files/pubs/2011-09_Interactive-Indirect-Illumination/GIVoxels-pg2011-authors.pdf" target="_blank">Interactive Indirect Illumination Using Voxel Cone Tracing</a>, SIGGRAPH 2009 Course  
Ritschel et al., <a href="https://people.mpi-inf.mpg.de/~ritschel/Papers/SSDO.pdf" target="_blank">Approximating Dynamic Global Illumination in Image Space</a>, I3D 2009

第 6 周

May 1

**实时全局光照 3**（屏幕空间：SSDO，SSR） \[<a href="resources/GAMES202_Lecture_09.pdf" target="_blank">课件</a>\]  
阅读材料：第 11.4 章（Directional Occlusion）：第 11.4.3 节；  
第 11.6 章（Specular Global Illumination）：第 11.6.5 节；  
Ritschel et al., <a href="https://www.ea.com/frostbite/news/stochastic-screen-space-reflections" target="_blank">Stochastic Screen-Space Reflections</a>, SIGGRAPH 2015 course  
<a href="resources/GAMES202_HW3.pdf" target="_blank">作业 3</a> 发布

第 7 周

May 8

**实时高质量着色 1**（表面模型：Microfacet Model, GGX, Multiple Bounce Approximation） \[<a href="resources/GAMES202_Lecture_10.pdf" target="_blank">课件</a>\]  
阅读材料：第 9 章（Physically Based Shading）：第 9.7 - 9.8 节；  
Walter et al., <a href="https://www.graphics.cornell.edu/~bjw/microfacetbsdf.pdf" target="_blank">Microfacet Models for Refraction through Rough Surfaces</a>, EGSR 2007  
Kulla and Conty, <a href="https://fpsunflower.github.io/ckulla/data/s2017_pbs_imageworks_slides_v2.pdf" target="_blank">Revisiting Physically Based Shading at Imageworks</a>, SIGGRAPH 2017 course

第 8 周

May 15

**实时高质量着色 2**（表面模型：Disney principled BRDF；方法：LTC；杂项：NPR） \[<a href="resources/GAMES202_Lecture_11.pdf" target="_blank">课件</a>\]  
阅读材料：第 15 章（Non-Photorealistic Rendering）：第 15.1 - 15.3 节；  
Brent Burley, <a href="https://www.disneyanimation.com/publications/physically-based-shading-at-disney/" target="_blank">Physically-Based Shading at Disney</a>, SIGGRAPH 2012 talk  
Hill and Heitz, <a href="https://blog.selfshadow.com/publications/s2016-advances/" target="_blank">Real-Time Area Lighting: a Journey from Research to Production</a>, SIGGRAPH 2016 course  
作业 4 发布

第 9 周

May 29

**实时光线追踪 1**（backprojection，motion vector，temporal accumulation） \[<a href="resources/GAMES202_Lecture_12.pdf" target="_blank">课件</a>\]  
阅读材料：Yang et al., <a href="http://behindthepixels.io/assets/files/TemporalAA.pdf" target="_blank">A Survey of Temporal Antialiasing Techniques</a>, EG 2020

第 10 周

Jun 5

**实时光线追踪 2**（joint bilateral filtering，other denoising techs，SVGF，RAE） \[<a href="resources/GAMES202_Lecture_13.pdf" target="_blank">课件</a>\]  
阅读材料：第 4 章（Ray Tracing）  
Kopf et al., <a href="https://johanneskopf.de/publications/jbu/" target="_blank">Joint Bilateral Upsampling</a>, SIGGRAPH 2007  
Schied et al., <a href="https://research.nvidia.com/publication/2017-07_Spatiotemporal-Variance-Guided-Filtering%3A" target="_blank">Spatiotemporal Variance-Guided Filtering: Real-Time Reconstruction for Path-Traced Global Illumination</a>, HPG 2017  
Chaitanya et al., <a href="https://research.nvidia.com/publication/interactive-reconstruction-monte-carlo-image-sequences-using-recurrent-denoising" target="_blank">Interactive Reconstruction of Monte Carlo Image Sequences using a Recurrent Denoising Autoencoder</a>, SIGGRAPH 2017  
作业 5 发布

第 11 周

Jun 12

**实时渲染中常用的工业界技术** （抗锯齿、超采样、cascaded/tiled/deferred shading，particles，engines，etc.） \[<a href="resources/GAMES202_Lecture_14.pdf" target="_blank">课件</a>\]

## Source snapshot 3

Source URL: https://games-cn.org/games202-slidesandvideo/

<div class="entry themeform">

录像回放：<https://www.bilibili.com/video/BV1YK4y1T7yY/>  
课程PPT：链接: <https://pan.baidu.com/s/1nkqxMTcnt1BtqFvu5wz-Rg> 密码: sv4g

<div class="clear">

</div>

</div>

## Downloaded and linked files

- [Light Propagation Volumes](assets/games202/Light_Propagation_Volumes.pdf) — [original URL](http://advances.realtimerendering.com/s2009/Light_Propagation_Volumes.pdf) — 4.7 MiB
- [A Survey of Temporal Antialiasing Techniques](assets/games202/TemporalAA.pdf) — [original URL](http://behindthepixels.io/assets/files/TemporalAA.pdf) — 3.4 MiB
- [Real Shading in Unreal Engine 4](assets/games202/2013SiggraphPresentationsNotes-26915738.pdf) — [original URL](https://cdn2.unrealengine.com/Resources/files/2013SiggraphPresentationsNotes-26915738.pdf) — 2.8 MiB
- [Precomputation-Based Rendering](assets/games202/prtsurvey.pdf) — [original URL](https://cseweb.ucsd.edu/~ravir/prtsurvey.pdf) — 3.2 MiB
- [Percentage-Closer Soft Shadows](assets/games202/shadow_PCSS.pdf) — [original URL](https://developer.download.nvidia.com/shaderlibrary/docs/shadow_PCSS.pdf) — 1.7 MiB
- [Revisiting Physically Based Shading at Imageworks](assets/games202/s2017_pbs_imageworks_slides_v2.pdf) — [original URL](https://fpsunflower.github.io/ckulla/data/s2017_pbs_imageworks_slides_v2.pdf) — 17.0 MiB
- [Variance Soft Shadow Mapping](assets/games202/VSSM_PG2010.pdf) — [original URL](https://jankautz.com/publications/VSSM_PG2010.pdf) — 9.5 MiB
- [Approximating Dynamic Global Illumination in Image Space](https://people.mpi-inf.mpg.de/~ritschel/Papers/SSDO.pdf) — size unknown; failed: HTTPError: 404 Client Error: Not Found for url: https://people.mpi-inf.mpg.de/~ritschel/Papers/SSDO.pdf
- [Interactive Indirect Illumination Using Voxel Cone Tracing](assets/games202/GIVoxels-pg2011-authors.pdf) — [original URL](https://research.nvidia.com/sites/default/files/pubs/2011-09_Interactive-Indirect-Illumination/GIVoxels-pg2011-authors.pdf) — 11.7 MiB
- [作业 0](assets/games202/GAMES202_HW0.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_HW0.pdf) — 678.6 KiB
- [作业 1](assets/games202/GAMES202_HW1.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_HW1.pdf) — 2.6 MiB
- [作业 2](assets/games202/GAMES202_HW2.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_HW2.pdf) — 2.1 MiB
- [作业 3](assets/games202/GAMES202_HW3.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_HW3.pdf) — 6.6 MiB
- [课件](assets/games202/GAMES202_Lecture_01.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_01.pdf) — 45.4 MiB
- [课件](assets/games202/GAMES202_Lecture_02.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_02.pdf) — 15.0 MiB
- [课件](assets/games202/GAMES202_Lecture_03.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_03.pdf) — 14.1 MiB
- [课件](assets/games202/GAMES202_Lecture_04.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_04.pdf) — 11.8 MiB
- [课件](assets/games202/GAMES202_Lecture_05.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_05.pdf) — 13.0 MiB
- [课件](assets/games202/GAMES202_Lecture_06.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_06.pdf) — 11.8 MiB
- [课件](assets/games202/GAMES202_Lecture_07.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_07.pdf) — 23.0 MiB
- [课件](assets/games202/GAMES202_Lecture_08.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_08.pdf) — 29.4 MiB
- [课件](assets/games202/GAMES202_Lecture_09.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_09.pdf) — 14.3 MiB
- [课件](assets/games202/GAMES202_Lecture_10.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_10.pdf) — 17.6 MiB
- [课件](assets/games202/GAMES202_Lecture_11.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_11.pdf) — 23.8 MiB
- [课件](assets/games202/GAMES202_Lecture_12.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_12.pdf) — 27.7 MiB
- [课件](assets/games202/GAMES202_Lecture_13.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_13.pdf) — 10.5 MiB
- [课件](assets/games202/GAMES202_Lecture_14.pdf) — [original URL](https://sites.cs.ucsb.edu/~lingqi/teaching/resources/GAMES202_Lecture_14.pdf) — 34.7 MiB
- [Reflective Shadow Maps](assets/games202/p203-dachsbacher.pdf) — [original URL](https://users.soe.ucsc.edu/~pang/160/s13/proposal/mijallen/proposal/media/p203-dachsbacher.pdf) — 340.8 KiB
- [Microfacet Models for Refraction through Rough Surfaces](assets/games202/microfacetbsdf.pdf) — [original URL](https://www.graphics.cornell.edu/~bjw/microfacetbsdf.pdf) — 1.2 MiB

## Source repositories

No course-associated source repository was archived.


## Video, code, homework, and external resource links

- **Resource:** [http://smartchair.org/GAMES202](http://smartchair.org/GAMES202)
- **Resource:** [CES-Alpha](https://cn.ces-alpha.org/)
- **Resource:** [https://games-cn.org/games202-slidesandvideo/](https://games-cn.org/games202-slidesandvideo/)
- **Resource:** [https://pan.baidu.com/s/1nkqxMTcnt1BtqFvu5wz-Rg](https://pan.baidu.com/s/1nkqxMTcnt1BtqFvu5wz-Rg)
- **Resource:** [Interactive Reconstruction of Monte Carlo Image Sequences using a Recurrent Denoising Autoencoder](https://research.nvidia.com/publication/interactive-reconstruction-monte-carlo-image-sequences-using-recurrent-denoising)
- **Video:** [Bilibili 网站](https://www.bilibili.com/video/BV1YK4y1T7yY)
- **Video:** [https://www.bilibili.com/video/BV1YK4y1T7yY/](https://www.bilibili.com/video/BV1YK4y1T7yY/)
