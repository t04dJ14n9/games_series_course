# GAMES203: 三维重建和理解 — Official Course Materials

> Source: https://games-cn.org/games203sanweishijuehelijie/
> Collected: 2026-07-13
> Published: Unknown

This file preserves cleaned snapshots of the official course pages and a provenance list for every linked document discovered during collection.

## Source snapshot 1

Source URL: https://games-cn.org/games203sanweishijuehelijie/

<div class="entry themeform">

<img src="https://games-cn.org/wp-content/uploads/2021/07/GAMES203-2.png" class="alignnone size-full wp-image-8827" loading="lazy" srcset="https://games-cn.org/wp-content/uploads/2021/07/GAMES203-2.png 1123w, https://games-cn.org/wp-content/uploads/2021/07/GAMES203-2-225x300.png 225w, https://games-cn.org/wp-content/uploads/2021/07/GAMES203-2-768x1026.png 768w, https://games-cn.org/wp-content/uploads/2021/07/GAMES203-2-767x1024.png 767w" sizes="(max-width: 1123px) 100vw, 1123px" width="1123" height="1500" />

**课程简介：**

这门课程主要讲述三维几何处理和三维视觉里面两个核心的问题：三维重建和三维理解。三维重建的目标是从扫描的点云或者图片来重建三维物体和三维场景。这门课将讲述三维重建里面的核心任务比如扫描、注册、曲面重建、运动恢复结构和多视图匹配等。三维理解是从三维数据中提出有用的信息。本课程讲述分类、分割和检测等任务。另外三维表示对三维理解非常重要，本课程也将讨论各种三维表示以及它们在三维理解中的运用。

**教师简介：**

黄其兴是德州大学奥斯丁分校计算机系的助理教授。他的研究领域包括计算机图形学、计算机视觉和机器学习。他在SIGGRAPH, CVPR, ICCV, ECCV, NeurIPS, ICML 等顶级会议发表了近六十篇文章。他是NSF Career 奖以及多个最佳论文奖的获得者。他在注册、重建以及物体理解上的工作在工业界得到了运用。黄教授最近的研究兴趣是混合物体表示以及共同学习的理论基础。

**直播方式：**

GAMES虎牙直播间 [webinar.games-cn.org](http://webinar.games-cn.org)

2021年7月9日起，北京时间 每周五上午10:00-11:50

**<span class="md-plain">课程QQ群：</span>**

314914825

**<span class="md-plain">课程主页：</span>**

<https://www.cs.utexas.edu/~huangqx/Games_3D_Recons_Understanding.html>

**<span class="md-plain">课程 BBS：</span>**

<https://games-cn.org/forums/forum/games203-forum/>

**课程 PPT 和视频：**

<https://games-cn.org/games203-slides/>

**前置课程：**

线性代数和概率论

**推荐教材：**

– Jorge Nocedal 等，”Numerical Optimization”

– Yi Ma 等，”An Invitation to 3D Vision”

– Mario Botsch 等，”Polygon Mesh Processing”

– Markus Gross 等，”Point-Based Graphics”

**课程大纲：**

见课程主页

 

<img src="https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-1024x197.png" class="alignnone wp-image-19809" loading="lazy" srcset="https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-1024x197.png 1024w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-300x58.png 300w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi-768x148.png 768w, https://games-cn.org/wp-content/uploads/2024/05/logo_100dpi.png 1043w" sizes="(max-width: 224px) 100vw, 224px" width="224" height="43" />

本课程的作业提交由[CES-Alpha](https://cn.ces-alpha.org/)提供。

<div class="clear">

</div>

</div>

## Source snapshot 2

Source URL: https://www.cs.utexas.edu/~huangqx/Games_3D_Recons_Understanding.html

<table data-border="0" data-cellspacing="0" data-cellpadding="5" width="100%">
<colgroup>
<col style="width: 33%" />
<col style="width: 33%" />
<col style="width: 33%" />
</colgroup>
<tbody>
<tr>
<td data-valign="TOP"><h5 id="the-university-of-texas-at-austin-computer-science-department"><a href="http://www.utexas.edu/">The University of Texas at Austin<br />
</a><a href="http://www.cs.utexas.edu/">Computer Science Department</a></h5></td>
<td data-valign="CENTER"><h2 id="games-advanced-course-3d-reconstruction-and-understanding">GAMES Advanced Course<br />
3D Reconstruction and Understanding<br />
</h2></td>
<td><h3 id="summer-2021">Summer 2021</h3></td>
</tr>
</tbody>
</table>

------------------------------------------------------------------------

## General Information:

**Time:** Fridays 10:00am-11:50am on [GAMES](http://games-cn.org) (Beijing Time).  
**Place:** http://webinar.games-cn.org/  
**Instructor:** [Qixing Huang](http://www.cs.utexas.edu/~huangqx/)

This course will cover a broad range of topics in the general area of 3D Vision and 3D Geometry Processing, ranging from 1) reconstructing 3D models from images and depth scans, 2) 3D representations (e.g., for neural networks), and 3) analysis and processing of 3D models. An unique characteristics of this course is that we will install the basic theory of numerical optimization throughout. The course is a graduate-level course that is self-contained.

**Prereqs:** The course assumes a good knowledge of linear algebra and probability.

**Textbooks (Not Required but Recommended):**

<img src="CS395T_Numerical_Optimization.jpg" style="float: left; margin-right: 10mm;" width="217" height="300" alt="CS395T_Numerical_Optimization.jpg" />

[**\[NW\]**: Numerical Optimization](http://www.springer.com/us/book/9780387303031)

<img src="CS395_3D_Vision.jpg" style="float: left; margin-right: 10mm;" width="188" height="300" alt="CS395_3D_Vision.jpg" />

[**\[MKSS\]**: An Invitation to 3D Vision](http://www.vision.ucla.edu/MASKS/)

<img src="CS395_Polygon_Mesh_Processing.jpg" style="float: left; margin-right: 10mm;" width="201" height="300" alt="CS395_Polygon_Mesh_Processing.jpg" />

[**\[BKPAL\]**:Polygon Mesh Processing](http://www.pmp-book.org/)

<img src="CS395T_Point_Based_Graphics.jpg" style="float: left; margin-right: 10mm;" width="243" height="300" alt="CS395T_Point_Based_Graphics.jpg" />

[**\[GP\]**: Point-Based Graphics](https://www.amazon.com/Point-Based-Graphics-Morgan-Kaufmann-Computer/dp/0123706041)

------------------------------------------------------------------------

## **Schedule:**

Date

Topics

Reading

Notes

July 9th

**(Reconstruction):** [Introduction and Scanning](2021_GAMES_Lecture_01.pdf)

July 16th

**(Reconstruction):** [Registration](2021_GAMES_Lecture_02.pdf)

[trimesh2](https://gfx.cs.princeton.edu/proj/trimesh2/), [multi-reg](https://github.com/huangqx/MultiScanRegistration), [Open3D](https://github.com/intel-isl/Open3D)

July 23th

**(Reconstruction):** [Surface Reconstruction](2021_GAMES_Lecture_03.pdf)

[Poisson Surface Reconstruction](https://github.com/mkazhdan/PoissonRecon)

July 30th

**(Reconstruction):**[Structure From Motion](2021_GAMES_Lecture_04.pdf)

August 6th

**(Reconstruction):**[Multi-View Stereo](2021_GAMES_Lecture_05.pdf)

August 13th

**(Reconstruction):**[Map Synchronization for Inverse Problems](2021_GAMES_Lecture_06.pdf)

August 20th

**(Representation):** [Point Cloud Processing](2021_GAMES_Lecture_07.pdf)

August 27th

**(Representation):** [Mesh Processing](2021_GAMES_Lecture_08.pdf)

September 10th

**(Deep Learning):** [3D Deep Learning](2021_GAMES_Lecture_09.pdf)

****

September 17th

**(Deep Learning):** [Geometric Deep Learning I](2021_GAMES_Lecture_10.pdf)

October 7th

**(Deep Learning):** [Geometric Deep Learning II](2021_GAMES_Lecture_11.pdf)

October 14th

**(Deep Learning):** [Geometric Deep Learning III](2021_GAMES_Lecture_12.pdf)

October 22th

**(Deep Learning):** Hybrid 3D Representations

October 29th

**(Deep Learning):** Course Warp&Up

------------------------------------------------------------------------

## **Course Reading (Being Updated):**

## **Reading Group 1 (Scanning)**:

[Real-Time 3D Model Acquisition](https://graphics.stanford.edu/papers/rt_model/rt_model.pdf) Szymon Rusinkiewicz,Olaf Hall-Holt, and Marc Levoy. ACM SIGGRAPH 2002.

[The 3D model Acquisition Pipeline](https://graphics.cs.yale.edu/sites/default/files/3d_acquisition.pdf)Fausto Bernardini and Holly Rushmeier. Computer Graphics Forum 2002.

[The digital Michelangelo Project: 3D Scanning of Large Statues. Marc Levoy, Kari Pulli, Brian Curless, Szymon Rusinkiewicz, David Koller, Lucas Pereira, Matt Ginzton, Sean Anderson, James Davis, Jeremy Ginsberg, Jonathan Shade, and Duane Fulk.](https://graphics.stanford.edu/papers/dmich-sig00/dmich-sig00-nogamma-comp-low.pdf)

## **Reading Group 2 (Registration)**:

[A Method for Registration of 3-D Shapes](http://www-evasion.inrialpes.fr/people/Franck.Hetroy/Teaching/ProjetsImage/2007/Bib/besl_mckay-pami1992.pdf). Paul J. Besl and Neil D. McKay. IEEE Transactions on Pattern Recognition and Machine Intelligence. 1992.

[Efficient Variants of the ICP Algorithm](https://www.cs.princeton.edu/~smr/papers/fasticp/fasticp_paper.pdf). Szymon Rusinkiewicz and Marc Levoy. 2001.

[Geometry and Convergence Analysis of Algorithms for Registration of 3D Shapes](https://www.cs.utexas.edu/~huangqx/ijcv06_conv.pdf). Helmut Pottmann, Qixing Huang, Yongliang Yang, and Shimin Hu. International Journal of Computer Vision. 2006.

["High Quality Pose Estimation by Aligning Multiple Scans to a Latent Map."](http://www.cs.utexas.edu/~huangqx/icra10.pdf)Qixing Huang and Dragomir Anguelov. IEEE International Conference on Robotics and Automation 2010.

["DynamicFusion: Reconstruction and Tracking of Non-rigid Scenes in Real-Time."](http://grail.cs.washington.edu/projects/dynamicfusion/)Richard Newcombe, Dieter Fox, and Steve Seitz. CVPR 2015.

## **Reading Group 3 (Surface Reconstruction)**:

[Screened Poisson Surface Reconstruction](http://www.cs.jhu.edu/~misha/MyPapers/ToG13.pdf).Michael Kazhdan AND Hugues Hoppe. ACM TOG 2013.

[Surface Reconstruction from Unorganized Points](https://graphics.pixar.com/library/Reconstruction/paper.pdf). Hugues Hoppe, Tony DeRose, Tom Duchamp, John McDonald, and Werner Stuetzle. SIGGRAPH 1992.

[The Power Crust](https://www.cs.ucdavis.edu/~amenta/pubs/sm.pdf) Nina Amenta Sunghee Choi and Ravi Krishna Kolluri.

[The Ball-Pivoting Algorithm for Surface Reconstruction.](https://vgc.poly.edu/~csilva/papers/tvcg99.pdf) . F. Bernardini, J. Mittleman, H. Rushmeier, C. Silva, and G. Taubin. IEEE TVCG. 1999.

## **Reading Group 4 (Structure-From-Motion)**:

[Structure-From-Motion Revisited](https://www.cv-foundation.org/openaccess/content_cvpr_2016/html/Schonberger_Structure-From-Motion_Revisited_CVPR_2016_paper.html). Johannes L. Schonberger and Jan-Michael Frahm; Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR), 2016, pp. 4104-4113.

[A Survey of Structure from Motion](https://arxiv.org/pdf/1701.08493.pdf)Onur Ozyesil, Vladislav Voroninski, Ronen Basri, and Amit Singer. Acta Numerica Acta Numerica. 2017.

## **Reading Group 5 (Multi-View Stereo)**:

["Accurate, Dense, and Robust Multi-View Stereopsis."](http://www.cse.wustl.edu/~furukawa/papers/pami08a.pdf).Yasutaka Furukawa and Jean Ponce. PAMI, August 2010.

["DeepStereo: Learning to Predict New Views From the World's Imagery."](https://www.cs.cornell.edu/~snavely/publications/papers/deepstereo_cvpr2016.pdf).John Flynn, Ivan Neulander, James Philbin, and Noah Snavely. CVPR 2016. **Presenter: Tianyu Cheng**

## **Reading Group 6 (Map Synchronization)**:

[Angular Synchronization by Eigenvectors and Semidefinite Programming](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3003935/pdf/nihms181381.pdf). Amit Singer. Applied and computational harmonic analysis 30 (1), 20-36. 2011.

[Consistent Shape Maps via Semidefinite Programming](https://www.cs.utexas.edu/~huangqx/hg-csmsdp-13.pdf). Qixing Huang and Leonidas Guibas. Symposium on Geometry Processing 2013.

[Exact and Stable Recovery of Rotations for Robust Synchronization](https://web.math.princeton.edu/~amits/publications/sync_ima.pdf). Lanhui Wang and Amit Singer. Information and Inference: A Journal of the IMA, 2013

[Functional map networks for analyzing and exploring large shape collections](https://www.cs.utexas.edu/~huangqx/func_map_sig14.pdf). Qixing Huang, Fan Wang, Leonidas Guibas. ACM Transactions on Graphics (TOG), 33(4), 2014.

[Learning transformation synchronization](https://arxiv.org/pdf/1901.09458.pdf). Xiangru Huang, Zhenxiao Liang, Xiaowei Zhou, Yao Xie, Leonidas J Guibas, Qixing Huang. Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition, 8082-8091, 2019.

[Translation synchronization via truncated least squares](https://www.cs.utexas.edu/~xrhuang/publications/TranSync.pdf). Xiangru Huang, Zhenxiao Liang, Chandrajit Bajaj, Qixing Huang. Advances in neural information processing systems, 1459-1468, 2017.

## **Reading Group 6 (Map Synchronization)**:

[Angular Synchronization by Eigenvectors and Semidefinite Programming](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3003935/pdf/nihms181381.pdf). Amit Singer. Applied and computational harmonic analysis 30 (1), 20-36. 2011.

[Consistent Shape Maps via Semidefinite Programming](https://www.cs.utexas.edu/~huangqx/hg-csmsdp-13.pdf). Qixing Huang and Leonidas Guibas. Symposium on Geometry Processing 2013.

[Exact and Stable Recovery of Rotations for Robust Synchronization](https://web.math.princeton.edu/~amits/publications/sync_ima.pdf). Lanhui Wang and Amit Singer. Information and Inference: A Journal of the IMA, 2013

[Functional map networks for analyzing and exploring large shape collections](https://www.cs.utexas.edu/~huangqx/func_map_sig14.pdf). Qixing Huang, Fan Wang, Leonidas Guibas. ACM Transactions on Graphics (TOG), 33(4), 2014.

[Learning transformation synchronization](https://arxiv.org/pdf/1901.09458.pdf). Xiangru Huang, Zhenxiao Liang, Xiaowei Zhou, Yao Xie, Leonidas J Guibas, Qixing Huang. Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition, 8082-8091, 2019.

[Translation synchronization via truncated least squares](https://www.cs.utexas.edu/~xrhuang/publications/TranSync.pdf). Xiangru Huang, Zhenxiao Liang, Chandrajit Bajaj, Qixing Huang. Advances in neural information processing systems, 1459-1468, 2017.

## **Reading Group 7 (Point Cloud)**:

[Pointshop 3D: An Interactive System for Point-Based Surface Editing](https://cgl.ethz.ch/Downloads/Publications/Papers/2002/p_Zwi02.pdf). Matthias Zwicker, Mark Pauly, Oliver Knoll, and Markus Gross. SIGGRAPH '02: Proceedings of the 29th Annual Conference on Computer Graphics and Interactive Technique, July 2002 Pages 322–329.

[Efficient Simplification of Point-Sampled Surfaces](https://www.graphics.rwth-aachen.de/media/papers/p_Pau021.pdf). Mark Pauly, Markus Gross, and Leif P. Kobbelt. IEEE Visualization 2001.

[Shape Modeling with Point-Sampled Geometry](https://lgg.epfl.ch/publications/2003/pauly_2003_SMP.pdf). Mark Pauly and Richard Keiser and Leif P. Kobbelt, and Markus Gross. ACM Transactions on Graphics, Volume 22, Issue 3, July, pages 641–650, 2013

## **Reading Group 8 (Mesh Processing)**:

[Polygonal Mesh Processing](http://www.pmp-book.org/). Mario Bostch. Leif Kobbelt, Mark Pauly, Pierre Alliez, and Bruno Levy, 2010.

## Source snapshot 3

Source URL: https://games-cn.org/games203-slides/

<div class="entry themeform">

视频：<https://www.bilibili.com/video/BV1pw411d7aS>

PPT：[链接](https://pan.baidu.com/s/18Nh8AQLXgiPhqOXwVtgWzg) 密码: 4qqb

<div class="clear">

</div>

</div>

## Downloaded and linked files

- [A Method for Registration of 3-D Shapes](http://www-evasion.inrialpes.fr/people/Franck.Hetroy/Teaching/ProjetsImage/2007/Bib/besl_mckay-pami1992.pdf) — 273.0 B; failed: HTTPError: 404 Client Error: Not Found for url: http://www-evasion.inrialpes.fr/people/Franck.Hetroy/Teaching/ProjetsImage/2007/Bib/besl_mckay-pami1992.pdf
- [Screened Poisson Surface Reconstruction](assets/games203/ToG13.pdf) — [original URL](http://www.cs.jhu.edu/~misha/MyPapers/ToG13.pdf) — 25.0 MiB
- ["High Quality Pose Estimation by Aligning Multiple Scans to a Latent Map."](assets/games203/icra10.pdf) — [original URL](http://www.cs.utexas.edu/~huangqx/icra10.pdf) — 1.8 MiB
- ["Accurate, Dense, and Robust Multi-View Stereopsis."](http://www.cse.wustl.edu/~furukawa/papers/pami08a.pdf) — size unknown; failed: SSLError: HTTPSConnectionPool(host='www.cse.wustl.edu', port=443): Max retries exceeded with url: /~furukawa/papers/pami08a.pdf (Caused by SSLError(SSLCertVerificationError(1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1081)')))
- [A Survey of Structure from Motion](assets/games203/1701.08493.pdf) — [original URL](https://arxiv.org/pdf/1701.08493.pdf) — 4.3 MiB
- [Learning transformation synchronization](assets/games203/1901.09458.pdf) — [original URL](https://arxiv.org/pdf/1901.09458.pdf) — 6.1 MiB
- [Pointshop 3D: An Interactive System for Point-Based Surface Editing](assets/games203/p_Zwi02.pdf) — [original URL](https://cgl.ethz.ch/Downloads/Publications/Papers/2002/p_Zwi02.pdf) — 1.2 MiB
- [The 3D model Acquisition Pipeline](assets/games203/3d_acquisition.pdf) — [original URL](https://graphics.cs.yale.edu/sites/default/files/3d_acquisition.pdf) — 3.0 KiB
- [Surface Reconstruction from Unorganized Points](assets/games203/paper.pdf) — [original URL](https://graphics.pixar.com/library/Reconstruction/paper.pdf) — 424.9 KiB
- [The digital Michelangelo Project: 3D Scanning of Large Statues. Marc Levoy, Kari Pulli, Brian Curless, Szymon Rusinkiewicz, David Koller, Lucas Pereira, Matt Ginzton, Sean Anderson, James Davis, Jeremy Ginsberg, Jonathan Shade, and Duane Fulk.](assets/games203/dmich-sig00-nogamma-comp-low.pdf) — [original URL](https://graphics.stanford.edu/papers/dmich-sig00/dmich-sig00-nogamma-comp-low.pdf) — 3.5 MiB
- [Real-Time 3D Model Acquisition](assets/games203/rt_model.pdf) — [original URL](https://graphics.stanford.edu/papers/rt_model/rt_model.pdf) — 3.2 MiB
- [Shape Modeling with Point-Sampled Geometry](assets/games203/pauly_2003_SMP.pdf) — [original URL](https://lgg.epfl.ch/publications/2003/pauly_2003_SMP.pdf) — 88.8 KiB
- [The Ball-Pivoting Algorithm for Surface Reconstruction.](https://vgc.poly.edu/~csilva/papers/tvcg99.pdf) — size unknown; failed: SSLError: HTTPSConnectionPool(host='vgc.poly.edu', port=443): Max retries exceeded with url: /~csilva/papers/tvcg99.pdf (Caused by SSLError(SSLError(1, '[SSL: WRONG_VERSION_NUMBER] wrong version number (_ssl.c:1081)')))
- [Exact and Stable Recovery of Rotations for Robust Synchronization](assets/games203/sync_ima.pdf) — [original URL](https://web.math.princeton.edu/~amits/publications/sync_ima.pdf) — 2.0 MiB
- ["DeepStereo: Learning to Predict New Views From the World's Imagery."](assets/games203/deepstereo_cvpr2016.pdf) — [original URL](https://www.cs.cornell.edu/~snavely/publications/papers/deepstereo_cvpr2016.pdf) — 7.5 MiB
- [Efficient Variants of the ICP Algorithm](assets/games203/fasticp_paper.pdf) — [original URL](https://www.cs.princeton.edu/~smr/papers/fasticp/fasticp_paper.pdf) — 784.3 KiB
- [The Power Crust](assets/games203/sm.pdf) — [original URL](https://www.cs.ucdavis.edu/~amenta/pubs/sm.pdf) — 9.1 MiB
- [Introduction and Scanning](assets/games203/2021_GAMES_Lecture_01.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_01.pdf) — 3.4 MiB
- [Registration](assets/games203/2021_GAMES_Lecture_02.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_02.pdf) — 4.8 MiB
- [Surface Reconstruction](assets/games203/2021_GAMES_Lecture_03.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_03.pdf) — 5.6 MiB
- [Structure From Motion](assets/games203/2021_GAMES_Lecture_04.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_04.pdf) — 3.9 MiB
- [Multi-View Stereo](assets/games203/2021_GAMES_Lecture_05.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_05.pdf) — 9.6 MiB
- [Map Synchronization for Inverse Problems](assets/games203/2021_GAMES_Lecture_06.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_06.pdf) — 6.0 MiB
- [Point Cloud Processing](assets/games203/2021_GAMES_Lecture_07.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_07.pdf) — 5.1 MiB
- [Mesh Processing](assets/games203/2021_GAMES_Lecture_08.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_08.pdf) — 7.2 MiB
- [3D Deep Learning](assets/games203/2021_GAMES_Lecture_09.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_09.pdf) — 8.4 MiB
- [Geometric Deep Learning I](assets/games203/2021_GAMES_Lecture_10.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_10.pdf) — 2.7 MiB
- [Geometric Deep Learning II](assets/games203/2021_GAMES_Lecture_11.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_11.pdf) — 4.4 MiB
- [Geometric Deep Learning III](assets/games203/2021_GAMES_Lecture_12.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/2021_GAMES_Lecture_12.pdf) — 5.7 MiB
- [Functional map networks for analyzing and exploring large shape collections](assets/games203/func_map_sig14.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/func_map_sig14.pdf) — 3.2 MiB
- [Consistent Shape Maps via Semidefinite Programming](assets/games203/hg-csmsdp-13.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/hg-csmsdp-13.pdf) — 3.3 MiB
- [Geometry and Convergence Analysis of Algorithms for Registration of 3D Shapes](assets/games203/ijcv06_conv.pdf) — [original URL](https://www.cs.utexas.edu/~huangqx/ijcv06_conv.pdf) — 4.8 MiB
- [Translation synchronization via truncated least squares](https://www.cs.utexas.edu/~xrhuang/publications/TranSync.pdf) — 280.0 B; failed: HTTPError: 404 Client Error: Not Found for url: https://www.cs.utexas.edu/~xrhuang/publications/TranSync.pdf
- [Efficient Simplification of Point-Sampled Surfaces](assets/games203/p_Pau021.pdf) — [original URL](https://www.graphics.rwth-aachen.de/media/papers/p_Pau021.pdf) — 2.7 MiB
- [Angular Synchronization by Eigenvectors and Semidefinite Programming](assets/games203/nihms181381.pdf) — [original URL](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3003935/pdf/nihms181381.pdf) — 3.8 KiB

## Source repositories

No course-associated source repository was archived.


## Video, code, homework, and external resource links

- **Resource:** [CES-Alpha](https://cn.ces-alpha.org/)
- **Resource:** [https://games-cn.org/games203-slides/](https://games-cn.org/games203-slides/)
- **Resource:** [multi-reg](https://github.com/huangqx/MultiScanRegistration)
- **Resource:** [Open3D](https://github.com/intel-isl/Open3D)
- **Resource:** [Poisson Surface Reconstruction](https://github.com/mkazhdan/PoissonRecon)
- **Resource:** [链接](https://pan.baidu.com/s/18Nh8AQLXgiPhqOXwVtgWzg)
- **Video:** [https://www.bilibili.com/video/BV1pw411d7aS](https://www.bilibili.com/video/BV1pw411d7aS)
