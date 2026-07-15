# GAMES106: 现代图形绘制流水线原理与实践 — Official Course Materials

> Source: https://games-cn.org/games106/
> Collected: 2026-07-13
> Published: Unknown

This file preserves cleaned snapshots of the official course pages and a provenance list for every linked document discovered during collection.

## Source snapshot 1

Source URL: https://games-cn.org/games106/

<div class="post-inner group">

# GAMES106: 现代图形绘制流水线原理与实践

by <span class="vcard author"> <span class="fn"><a href="https://games-cn.org/author/ziqi-ye/" rel="author" title="文章作者 wenny">wenny</a></span> </span> · <span class="published">2023年3月22日</span>

<div class="clear">

</div>

<div class="entry themeform">

<div class="entry-inner">

<img src="https://games-cn.org/wp-content/uploads/2023/03/海报-01-01_毒霸看图1.jpg" class="alignnone size-full wp-image-16290" loading="lazy" srcset="https://games-cn.org/wp-content/uploads/2023/03/海报-01-01_毒霸看图1.jpg 900w, https://games-cn.org/wp-content/uploads/2023/03/海报-01-01_毒霸看图1-161x300.jpg 161w, https://games-cn.org/wp-content/uploads/2023/03/海报-01-01_毒霸看图1-549x1024.jpg 549w, https://games-cn.org/wp-content/uploads/2023/03/海报-01-01_毒霸看图1-768x1432.jpg 768w, https://games-cn.org/wp-content/uploads/2023/03/海报-01-01_毒霸看图1-824x1536.jpg 824w" sizes="(max-width: 900px) 100vw, 900px" width="900" height="1678" />

**课程简介：**

本课程将涵盖现代图形绘制流水线的基础原理，实践方法，以及优化技巧。绘制流水线可以类比为一个从几何、纹理、光照函数（着色器代码）三种输入得到像素输出的程序。而我们的课程也将全面覆盖（1）像素输出（2）几何输入（3）纹理输入（4）着色器代码这四个部分，并使用一个完整的工程框架将各部分串联起来，让你不仅仅学会图形绘制流水线的原理，而且能在把一个实际的绘制框架搭建起来，甚至能优化和改造其中的某些部分。  
众所周知，在真实的游戏和应用中，程序必须借助GPU的力量把一个个具体的三角面片“画”出来，而去协调软硬件完成绘制过程并把结果最终呈现在显示设备上的，就是绘制流水线。因为绘制流水线向上承接了具体应用（比如游戏引擎）发来的绘制服务请求，向下向GPU发布绘制指令并控制绘制过程，我们可以在某种程度上把图形绘制流水线类比成图形计算的“操作系统”。因此，只有弄懂了图形绘制流水线，才能搞明白绘制的底层原理，学会与GPU硬件打交道的方法，知道怎么在实际工作中去为引擎实现一个新的效果、优化一段代码的性能、改善一个场景的IO。事实上，大多数实时绘制相关的科研工作都是通过与绘制流水线打交道完成的，因此，这门课程也能帮助有志于深造的同学打开科研的大门。

**教师简介：**

霍宇驰，浙江大学CAD&CG国家重点实验室百人计划研究员，从事与光能传播相关的计算机图形学、视觉和计算光学方向的研究，目前主要研究真实感绘制、神经绘制、三维重建、光学神经网络相关问题。

袁亚振, 博士, 2018年毕业于浙江大学CAD&CG国家重点实验室, 研究方向为实时渲染中的优化技术, 包括自动Mesh/Shader LOD, 绘制管线优化等。发表过多篇论文, 包括ACM SIGGRAPH, ACM SIGGRAPH Asia、IEEE TVCG等, 现为腾讯公司游戏引擎开发高级工程师。

高希峰，北美腾讯光子技术中心专家研究员。有十几年的研究经验，主要研究兴趣是几何计算，面向计算机图形学，计算机辅助设计和分析，以及机器人等领域。在包括ACM SIGGRAPH/TOG, IEEE TVCG，ICRA, RA-L等多种期刊会议上发表论文50余篇。详情请见https://gaoxifeng.github.io/。

胡义伟，耶鲁计算机博士，即将作为Research Scientist就职于Adobe Research，从事计算机图形学纹理材质与渲染方面的研究。目前的研究主要利用可微渲染与生成式模型，解决程序化材质建模、逆向材质建模等问题。

高涛，硕士，2019年毕业于浙江大学CAD&CG国家重点实验室。现为相芯科技图形开发工程师。主要从事跨平台渲染引擎开发，以及在移动端上虚拟数字人的展现。

**直播方式：**

GAMES虎牙直播间 [webinar.games-cn.org](http://webinar.games-cn.org)

2023年4月5日起，北京时间 每周三下午 14:00-15:00

**<span class="md-plain">课程主页：</span>**

<https://zju-rendering.github.io/games106/>

**<span class="md-plain">课程群：</span>**

<img src="https://games-cn.org/wp-content/uploads/2023/03/微信图片_20230316113921.jpg" class="alignnone wp-image-16282" loading="lazy" width="272" height="606" />

**<span class="md-plain">课程 BBS：</span>**

<https://games-cn.org/forums/forum/games106-forum/>

**课程 PPT 和视频：**

<https://games-cn.org/games106-slides/>

**前置课程：**

了解如光栅化、几何、纹理、光照、变换等图形学基本概念，以及C++编程基础。建议选修GAMES 101相关课程。

**推荐教材：**

Vulkan编程指南

**课程大纲：**

【第一讲】现代图形绘制流水线导论 （1课时）

【第二讲】图形绘制流水线的基本原理与实践 （3课时）

【第三讲】图形绘制流水线的优化方法与工具 （1课时）

【第四讲】多粒度绘制方法 （1课时）

【第五讲】几何处理与简化 （3课时）

【第六讲】纹理生成与压缩 （1课时）

【第七讲】着色器细节层次与优化 （2课时）

【第八讲】现代图形绘制流水线前沿 （1课时）

**助教征集：**

本课程诚招助教若干人。主要工作为整理与批改作业，在课程群答疑解惑。助教需要有基本的图形学背景可以读懂减面算法作业，熟悉C++可以批改作业。有导师的在校学生请征求导师同意。欢迎感兴趣的小伙伴发送简历至：g.gaoxifeng@gmail.com。

 

<img src="https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-1024x197.png" class="alignnone wp-image-19809" loading="lazy" srcset="https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-1024x197.png 1024w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-300x58.png 300w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-768x148.png 768w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi.png 1043w" sizes="(max-width: 224px) 100vw, 224px" width="224" height="43" />

本课程的作业提交由[CES-Alpha](https://cn.ces-alpha.org/)提供。

</div>

<div class="clear">

</div>

</div>

</div>

## Source snapshot 2

Source URL: https://zju-rendering.github.io/games106/

<table style="width:100%;max-width:800px;border:0px;border-spacing:0px;border-collapse:separate;margin-right:auto;margin-left:auto;">
<colgroup>
<col style="width: 100%" />
</colgroup>
<tbody>
<tr style="padding:0px">
<td style="padding: 0px"><table style="width:100%;border:0px;border-spacing:0px;border-collapse:separate;margin-right:auto;margin-left:auto;">
<colgroup>
<col style="width: 100%" />
</colgroup>
<tbody>
<tr style="padding:0px">
<td style="padding: 2.5%; width: 63%; vertical-align: middle"><p>GAMES106: 现代图形绘制流水线原理与实践</p>
<p>2023 年春季学期（在线直播）<br />
</p>
<p><a href="images/overview.png"><img src="images/overview.png" class="hoverZoomLink" style="width:100%;max-width:100%" alt="profile photo" /></a><br />
</p></td>
</tr>
</tbody>
</table>
<table style="width:100%;border:0px;border-spacing:0px;border-collapse:separate;margin-right:auto;margin-left:auto;">
<colgroup>
<col style="width: 100%" />
</colgroup>
<tbody>
<tr>
<td style="padding: 20px; width: 100%; vertical-align: middle">课程介绍
<hr />
<p>本课程将涵盖现代图形绘制流水线的基础原理，实践方法，以及优化技巧。绘制流水线可以类比为一个从几何、纹理、光照函数（着色器代码）三种输入得到像素输出的程序。<br />
而我们的课程也将全面覆盖（1）像素输出（2）几何输入（3）纹理输入（4）着色器代码这四个部分，并使用一个完整的工程框架将各部分串联起来，让你不仅仅学会图形绘制流水线的原理，而且能在把一个实际的绘制框架搭建起来，甚至能优化和改造其中的某些部分。<br />
众所周知，在真实的游戏和应用中，程序必须借助GPU的力量把一个个具体的三角面片“画”出来，而去协调软硬件完成绘制过程并把结果最终呈现在显示设备上的，就是绘制流水线。因为绘制流水线向上承接了具体应用（比如游戏引擎）发来的绘制服务请求，向下向GPU发布绘制指令并控制绘制过程，我们可以在某种程度上把图形绘制流水线类比成图形计算的“操作系统”。<br />
因此，只有弄懂了图形绘制流水线，才能搞明白绘制的底层原理，学会与GPU硬件打交道的方法，知道怎么在实际工作中去为引擎实现一个新的效果、优化一段代码的性能、改善一个场景的IO。事实上，大多数实时绘制相关的科研工作都是通过与绘制流水线打交道完成的，因此，这门课程也能帮助有志于深造的同学打开科研的大门。</p>
直播方式
<p>GAMES 官方直播间 <a href="https://live.bilibili.com/24617282">webinar.games-cn.org</a><br />
北京时间 每周三下午 2:00 - 3:00，2023年4月5号开课</p>
课程需求
<p>了解如光栅化、几何、纹理、光照、变换等图形学基本概念，以及C++编程基础。建议选修<a href="https://sites.cs.ucsb.edu/~lingqi/teaching/games101.html">GAMES 101</a>相关课程。</p>
推荐教材
<p>《Vulkan编程指南》</p>
课程作业提交方法
<p>登录 <a href="%20http://cn.ces-alpha.org/course/register/GAMES106/">http://cn.ces-alpha.org/course/register/GAMES106/</a> 注册账号，填写个人信息。 输入验证码<strong>ilovegraphics</strong>，即可进入课程主页。</p></td>
</tr>
</tbody>
</table>
<hr />
<table style="width:100%;border:0px;border-spacing:0px;border-collapse:separate;margin-right:auto;margin-left:auto;">
<colgroup>
<col style="width: 100%" />
</colgroup>
<tbody>
<tr>
<td style="padding: 20px; width: 100%; vertical-align: middle">教师及助教信息
<p>主讲教师： <a href="http://www.cad.zju.edu.cn/home/huo/">霍宇驰</a><br />
邮箱： <a href="mailto:eehyc0@gmail.com">eehyc0@gmail.com</a><br />
教师简介：霍宇驰，浙江大学CAD&amp;CG国家重点实验室百人计划研究员，光线云科技技术顾问，之江实验室研究专家， 从事与光能传播相关的计算机图形学、 视觉和计算光学方向的研究，目前主要的兴趣为真实感绘制、神经绘制、三维重建、光学神经网络的相关问题。<br />
<br />
教师： 袁亚振<br />
教师简介：博士, 2018年毕业于浙江大学CAD&amp;CG国家重点实验室, 研究方向为实时渲染中的优化技术, 包括自动Mesh/Shader LOD, 绘制管线优化等。 发表过多篇论文, 包括ACM SIGGRAPH, ACM SIGGRAPH Asia、IEEE TVCG等, 现为腾讯公司游戏引擎开发专家。<br />
<br />
教师： <a href="https://gaoxifeng.github.io/">高希峰</a><br />
教师简介：北美腾讯光子技术中心专家研究员。有十几年的研究经验， 主要研究兴趣是几何计算，面向计算机图形学，计算机辅助设计和分析，以及机器人等领域。 在包括ACM SIGGRAPH/TOG, IEEE TVCG，ICRA, RA-L等多种期刊会议上发表论文50余篇。<br />
<br />
教师： 胡义伟<br />
教师简介：耶鲁计算机博士，即将作为Research Scientist就职于Adobe Research，从事计算机图形学纹理材质与渲染方面的研究。 目前的研究主要利用可微渲染与生成式模型，解决程序化材质建模、逆向材质建模等问题。<br />
<br />
教师： 高涛<br />
教师简介：硕士，2019年毕业于浙江大学CAD&amp;CG国家重点实验室。现为相芯科技图形开发工程师。 主要从事跨平台渲染引擎开发，以及在移动端上虚拟数字人的展现。<br />
<br />
助教： 戴雨欣<br />
邮箱： <a href="mailto:buttersdyx@gmail.com">buttersdyx@gmail.com</a><br />
<br />
助教： 姜伯汉<br />
邮箱： <a href="mailto:jiangbohan314@163.com">jiangbohan314@163.com</a><br />
<br />
助教： 陈文博<br />
邮箱： <a href="mailto:chaf@mail.ustc.edu.cn">chaf@mail.ustc.edu.cn</a><br />
<br />
助教： 刘紫檀<br />
邮箱： <a href="mailto:jauntyliu@mail.ustc.edu.cn">jauntyliu@mail.ustc.edu.cn</a><br />
<br />
助教： 梁任冬<br />
邮箱： <a href="mailto:admin@penguinliong.moe">admin@penguinliong.moe</a><br />
<br />
助教： 张源娣<br />
邮箱： <a href="mailto:zydiiii@outlook.com">zydiiii@outlook.com</a><br />
<br />
助教： 王怡贤<br />
邮箱： <a href="mailto:anastasiawangyx@gmail.com">Anastasiawangyx@gmail.com</a></p>
课程群
<p>qq群号：684119404<br />
<a href="images/qq.png"><img src="images/qq.png" class="hoverZoomLink" style="width:25%;max-width:25%" alt="profile photo" /></a><br />
</p>
课程BBS
<p><a href="http://games-cn.org/forums/forum/games106-forum/">http://games-cn.org/forums/forum/games106-forum/</a></p>
课程PPT
<p><a href="http://games-cn.org/games106-slides/">http://games-cn.org/games106-slides/</a></p></td>
</tr>
</tbody>
</table>
<hr />
<table style="width:100%;border:0px;border-spacing:0px;border-collapse:separate;margin-right:auto;margin-left:auto;">
<colgroup>
<col style="width: 100%" />
</colgroup>
<tbody>
<tr>
<td style="padding: 20px; width: 100%; vertical-align: middle">课程大纲
<hr />
<table data-border="1" data-frame="hsides" data-rules="rows" data-cellspacing="0" width="100%">
<tbody>
<tr>
<td rowspan="2" width="20%">1.</td>
<td rowspan="2" width="20%">2023.4.5</td>
<td><strong>现代图形绘制流水线导论。（1课时）</strong></td>
</tr>
<tr>
<td>作业:搭建环境</td>
</tr>
<tr>
<td rowspan="2" width="20%">2.</td>
<td rowspan="2" width="20%">2023.4.12 - 2023.5.10</td>
<td><strong>图形绘制流水线的基本原理与实践。（3课时）</strong></td>
</tr>
<tr>
<td>作业: a complete scene using Vulkan</td>
</tr>
<tr>
<td rowspan="2" width="20%">3.</td>
<td rowspan="2" width="20%">2023..</td>
<td><strong>图形绘制流水线的优化方法与工具。（1课时）</strong></td>
</tr>
<tr>
<td>作业: VRS</td>
</tr>
<tr>
<td rowspan="2" width="20%">4.</td>
<td rowspan="2" width="20%">2023..</td>
<td><strong>多粒度绘制方法。（1课时）</strong></td>
</tr>
<tr>
<td>作业: profile 报告</td>
</tr>
<tr>
<td rowspan="2" width="20%">5.</td>
<td rowspan="2" width="20%">2023..</td>
<td><strong>几何处理与简化。（3课时）</strong></td>
</tr>
<tr>
<td>作业: high-res mesh + high-res uv + simplification rate -&gt; low-res mesh + low-res uv</td>
</tr>
<tr>
<td rowspan="2" width="20%">6.</td>
<td rowspan="2" width="20%">2023..</td>
<td><strong>纹理生成与压缩。（1课时）</strong></td>
</tr>
<tr>
<td>作业: bonus : offline texture generation (filter) + main : compression</td>
</tr>
<tr>
<td rowspan="2" width="20%">7.</td>
<td rowspan="2" width="20%">2023..</td>
<td><strong>Shader细节层次与优化。</strong></td>
</tr>
<tr>
<td>作业: LOD system</td>
</tr>
<tr>
<td rowspan="2" width="20%">8.</td>
<td rowspan="2" width="20%">2023..</td>
<td><strong>现代图形绘制流水线前沿。</strong></td>
</tr>
<tr>
<td>作业: -</td>
</tr>
</tbody>
</table>
<hr /></td>
</tr>
</tbody>
</table></td>
</tr>
</tbody>
</table>

## Source snapshot 3

Source URL: https://games-cn.org/games106-slides/

<div class="entry themeform">

- 录像回放[链接（B站）](https://www.bilibili.com/video/BV1Uo4y1J7ie)
- Lecture 01：现代图形绘制流水线导论
  -  [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-01.pdf)
- Lecture 02：图形绘制流水线的基本原理与实践(一)
  -  [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-02.pdf)
- Lecture 03：图形绘制流水线的基本原理与实践(二)
  -  [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-03.pdf)
- Lecture 04：图形绘制流水线的基本原理与实践(三)
  -  [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-04.pdf)
- Lecture 05：多概率着色
  -  [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-05.pdf)
- Lecture 06：性能分析
  -  [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-06.pdf)
- Lecture 07：几何处理与模型减面引言
  -  [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-07.pdf)
- Lecture 08：几何处理与模型减面之保纹理的模型减面
  -  [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-08.pdf)
- Lecture 09：几何处理与模型减面之不保纹理的减面算法
  -  [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-09.pdf)
- Lecture 10：纹理生成与压缩
  -  [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-10.pdf)
- Lecture 11：着色器优化
  -  [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-11.pdf)
- Lecture 12：流水线LOD 技术
  - [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-12.pdf)
- Lecture 13：流水线新进展
  - [PDF版](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-13.pdf)

<div class="clear">

</div>

</div>

## Downloaded and linked files

- [PDF版](assets/games106/GAMES106-01.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-01.pdf) — 23.1 MiB
- [PDF版](assets/games106/GAMES106-02.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-02.pdf) — 8.5 MiB
- [PDF版](assets/games106/GAMES106-03.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-03.pdf) — 9.2 MiB
- [PDF版](assets/games106/GAMES106-04.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-04.pdf) — 7.8 MiB
- [PDF版](assets/games106/GAMES106-05.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-05.pdf) — 9.8 MiB
- [PDF版](assets/games106/GAMES106-06.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-06.pdf) — 8.9 MiB
- [PDF版](assets/games106/GAMES106-07.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-07.pdf) — 22.1 MiB
- [PDF版](assets/games106/GAMES106-08.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-08.pdf) — 11.9 MiB
- [PDF版](assets/games106/GAMES106-09.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-09.pdf) — 21.7 MiB
- [PDF版](assets/games106/GAMES106-10.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-10.pdf) — 19.6 MiB
- [PDF版](assets/games106/GAMES106-11.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-11.pdf) — 3.7 MiB
- [PDF版](assets/games106/GAMES106-12.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-12.pdf) — 2.9 MiB
- [PDF版](assets/games106/GAMES106-13.pdf) — [original URL](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES106/GAMES106-13.pdf) — 7.4 MiB

## Source repositories

No course-associated source repository was archived.


## Video, code, homework, and external resource links

- **Resource:** [http://games-cn.org/games106-slides/](http://games-cn.org/games106-slides/)
- **Resource:** [CES-Alpha](https://cn.ces-alpha.org/)
- **Resource:** [https://games-cn.org/games106-slides/](https://games-cn.org/games106-slides/)
- **Video:** [webinar.games-cn.org](https://live.bilibili.com/24617282)
- **Video:** [链接（B站）](https://www.bilibili.com/video/BV1Uo4y1J7ie)
