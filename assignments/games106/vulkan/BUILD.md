# Building

The source tree vendors its header-only dependencies, including pinned GLM
0.9.9.8. Platform Vulkan loaders, SDK tools, window-system libraries, and GPU
drivers remain system dependencies.

## <img src="./images/windowslogo.png" alt="" height="32px"> Windows
Use the provided CMakeLists.txt with [CMake](https://cmake.org) to generate a build configuration for your favorite IDE or compiler, e.g.:

```
cmake -G "Visual Studio 16 2019" -A x64
```

## <img src="./images/linuxlogo.png" alt="" height="32px"> Linux

Use the provided CMakeLists.txt with [CMake](https://cmake.org) to generate a build configuration for your favorite IDE or compiler.

##### [Window system integration](https://www.khronos.org/registry/vulkan/specs/1.0-wsi_extensions/html/vkspec.html#wsi)
- **XCB**: Default WSI (if no cmake option is specified)
- **Wayland**: Use cmake option ```USE_WAYLAND_WSI``` (```-DUSE_WAYLAND_WSI=ON```)
- **DirectFB**: Use cmake option ```USE_DIRECTFB_WSI``` (```-DUSE_DIRECTFB_WSI=ON```)
- **DirectToDisplay**: Use cmake option ```USE_D2D_WSI``` (```-DUSE_D2D_WSI=ON```)

## <img src="./images/androidlogo.png" alt="" height="32px"> [Android](android/)

Building on Android is done using the [Gradle Build Tool](https://gradle.org/):

```
cd android
./gradlew assembleDebug
```
This will download gradle locally, build all samples and output the apks to ```android\examples\bin```.

On Windows execute `gradlew.bat assembleDebug`.

If you want to build and install on a connected device or emulator image, run ```gradle installDebug``` instead.

## <img src="./images/applelogo.png" alt="" height="32px"> [iOS and macOS](xcode/)

Building for *iOS* and *macOS* is done using the [examples](xcode/examples.xcodeproj) *Xcode* project found in the [xcode](xcode) directory. These examples use the [**MoltenVK**](https://moltengl.com/moltenvk) Vulkan driver to provide Vulkan support on *iOS* and *macOS*, and require an *iOS* or *macOS* device that supports *Metal*. Please see the [MoltenVK Examples readme](xcode/README_MoltenVK_Examples.md) for more info on acquiring **MoltenVK** and building and deploying the examples on *iOS* and *macOS*.

##### MacOS
The verified Apple Silicon lane uses Homebrew's Vulkan loader, MoltenVK,
validation layers, CMake, and Ninja. The complete configure/build command is:

```sh
brew install cmake ninja vulkan-loader molten-vk vulkan-validationlayers \
  glslang spirv-tools

cmake -S . -B build/macos -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DVulkan_INCLUDE_DIR=/opt/homebrew/include \
  -DVulkan_LIBRARY=/opt/homebrew/lib/libvulkan.dylib
cmake --build build/macos \
  --target homework0 homework1 homework4 homework5 --parallel
```

Run a validation/capture smoke with the course-level
`../verify_macos.sh`. It supplies the MoltenVK ICD and validation-layer paths
and records actual swapchain pixels. HW2 requires NVIDIA's
`VK_NV_shading_rate_image` and is intentionally excluded from this macOS lane.

The legacy Xcode project can also be generated with:
```
cmake -G "Xcode"
```
