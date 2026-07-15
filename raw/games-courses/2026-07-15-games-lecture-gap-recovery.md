# GAMES lecture-note gap recovery

- **Source:** [GAMES001 official course object store](https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES001/GAMES001-Lecture16.pptx); [GAMES204 official course page](https://www.pointspread.cn/games204); [GAMES204 official public Feishu folder](https://fv9fikyv7kp.feishu.cn/drive/folder/UKYrf6TKblyMuadXipucDNBQn2c)
- **Collected:** 2026-07-15
- **Published:** GAMES001 Lecture 16 was last modified 2024-07-10 according to the official object-store response; the GAMES204 folder reports 2023-10-23 for all 25 files.

## Recovery result

The two lecture-note gaps recorded in the 2026-07-13 ingest have been closed.

- GAMES001's public slides page lists a sixteenth lecture, *Topology*, but omits its file link. The predictable official object-store URL for `GAMES001-Lecture16.pptx` returns the missing deck. It is saved at [`assets/games001/GAMES001-Lecture16.pptx`](assets/games001/GAMES001-Lecture16.pptx).
- GAMES204's official course page points to a public Feishu folder whose JavaScript-rendered listing was not visible to the original static crawler. The folder contains lectures 01–24 plus one guest lecture. All 25 PDFs are saved under [`assets/games204/`](assets/games204/).

No authentication, access-control bypass, or unofficial mirror was used. Each GAMES204 file was downloaded through the public `Download` control exposed by the official folder.

## Validation

- `GAMES001-Lecture16.pptx`: recognized as Microsoft PowerPoint 2007+; `unzip -t` reports no compressed-data errors.
- GAMES204: 25 files; all are recognized as PDFs and all pass `pdfinfo` parsing.
- GAMES204 archive size: 184 MiB.

## SHA-256 inventory

```text
c96603be28403e71890175c6644d045efab6ac5d9ad719337b26dc399a369fd5  assets/games001/GAMES001-Lecture16.pptx
8b57cee328f7e7c44b8ac31c7938f64c1bf01f425f8e19734c1d212150ec6222  assets/games204/#Guest Lecture 01_Computation Light Field and Holographic Displays.pdf
5259e42c55a6b3622906bc85e53d487596a0c62ac9783b245bea0f339f00e546  assets/games204/Lecture 11_ComputingToolkit- Image Gradient and Processing I.pdf
88e22ceac1d14691a2f6ded44aa3bca248d64cca4641e4f1c915ef3738530936  assets/games204/Lecture 12_Computing Toolbox- Image Gradient and Processing II.pdf
227e0ad91792f00d9b4489d457ca160ace613fc93bbaa525da9472f342631016  assets/games204/Lecture 13_Computing Toolbox- Image Blurry.pdf
91e0017560830e8f362e6323a2876c93c2b2c397973bdcac3d2b61b851d71cdf  assets/games204/Lecture 14_Image Deconvolution with the Half Quadratic Splitting (HQS) Method.pdf
c4ca58d9cac6a3401af091e644ba33a9ff00a7dc05261b95e2b0ace44f43350a  assets/games204/Lecture 15_Computing Toolbox- The Alternating Direction Method of Multipliers (ADMM) and Applications.pdf
a6b23f03c087642000419ba2bf1128ba160c184e1e19fc318b505bd0ea57dd66  assets/games204/Lecture 16_Computational Illumination I.pdf
a919392e774b829969ca2d45e75c444e5a3887f9c94b703f82514aafb1d5b60b  assets/games204/Lecture 17_Computational Illumination II.pdf
320cd9113ab6a2ed78fe53d2441ed744e40711acdd2346d0d6a5c4dbfee8ddbf  assets/games204/Lecture 18_Temporal Encoding：Time-of-flight Imaging.pdf
87a7eb8d16d39a49d8b6ee0b893ec2188d7fdfbc64ea4d248360fb4efddb10d7  assets/games204/Lecture 19_Temporal Encoding II_Non-line-of-sight Imaging.pdf
38363959d5c4add57db05cd359d29758b1393804e65387a6bd7f4d462720934a  assets/games204/Lecture 20_Temporal Encoding III：Indirect Time-of-flight Imaging.pdf
7a8652215d9916bd6907d189f9ab1f6ccf3e2d4f961562b3338b3d51de3c7175  assets/games204/Lecture 21_Temporal Encoding IV：Indirect Time-of-flight Imaging II.pdf
3a4a6ec92f9c0e9e127c6e012bba745794f75009ce087697f23b1d4732c23b26  assets/games204/Lecture 22_Temporal Encoding V -Time Encoded Photography.pdf
c19720d592d3cc5a70759d176840dd751d26f0a8adc785ff9049d88ac9730a6d  assets/games204/Lecture 23_Spatial Encoding- Coded Photography.pdf
5d38b32e467d860ced1ab217ae37e75728d2019676282f2ebca42052bb54c6e8  assets/games204/Lecture 24_End-to-end Computational Camera Design.pdf
2e4a8f039a009fda3895b9839ff1ceba9b44faa3cbcad59738d37ed19ae1bf11  assets/games204/Lecture01_Introduction.pdf
4de7445538f1e77356f89d3ad9d7139f6223bf919a84d9706f41be9f7d3dca3c  assets/games204/Lecture02_Color and HumanVisual System I.pdf
69d1060c276189bdc3676fb934a01b89fb86ed47e35259656e23bc9e3bc65efb  assets/games204/Lecture03 Color and Human Visual System II.pdf
67f3c0174e886eb3061b3eb2ee3a5a3565437414ccfcf663e2b3d06552b7cdb4  assets/games204/Lecture04_Cameras_small.pdf
47781f1f2c4e49337e953e9f0b3e96a1ed5796f6f7b0681a76390b094fc5201b  assets/games204/Lecture05_Image_Processing_Pipeline.pdf
798439aaab1f5b3a176a4d0f6ed2f4ec7b3b9e72920a4bbc46ae3639eac4e4c2  assets/games204/Lecture06 High Dynamic Range Imaging and Tonemapping small.pdf
6b5c281a6133fbcddd6c6040afd5c67e70e934acc6764f53f7a9d79d6647a41d  assets/games204/Lecture07_Display_Introduction_peng_2022.pdf
a5213138bcc0bb0daf39a50e4165f35c694f9ef2847948df52169abd666c5d40  assets/games204/Lecture08_ImagingToolBox-Lens&Abberations.pdf
d8b677b188b06c68433915608927531129091cb9fdb9a7b5764a7490ad4e8993  assets/games204/Lecture09_Imaging ToolboxWavefront Analysis and Other Optics.pdf
ee2bb3ae5119e4e11dd0e3356499daeb9c7a9e346cd317be95079b12913380d0  assets/games204/Lecture10_Image Noise Formation.pdf
```
