# evoviz: visor de la evolución (se añade desde neat-snn/CMakeLists.txt con -DNEAT_BUILD_EVOVIZ=ON).
# Núcleo sin OpenGL (campaña, repetición, escena, video): se compila en cualquier máquina y tiene pruebas sin pantalla.
# GUI (GLFW + ImGui + ImPlot): -DEVOVIZ_GUI=ON (por defecto); necesita libglfw3-dev y los clones de evoviz/external/ (setup_ubuntu.sh).
add_library(evoviz_core STATIC src/campaign.cpp src/replay.cpp src/scene.cpp src/video.cpp)
target_include_directories(evoviz_core PUBLIC src)
target_link_libraries(evoviz_core PUBLIC neat)
target_compile_definitions(evoviz_core PUBLIC EVOVIZ_ROOT="${CMAKE_SOURCE_DIR}")

add_executable(evoviz_readckpt tests/read_ckpt.cpp)
target_link_libraries(evoviz_readckpt PRIVATE evoviz_core)
add_executable(evoviz_replay tests/replay_test.cpp)
target_link_libraries(evoviz_replay PRIVATE evoviz_core)

option(EVOVIZ_GUI "Compilar la ventana de evoviz (GLFW + ImGui + ImPlot)" ON)
if(EVOVIZ_GUI)
  find_package(glfw3 3.3 REQUIRED)
  find_package(OpenGL REQUIRED)
  set(IMGUI_DIR "${CMAKE_CURRENT_SOURCE_DIR}/external/imgui")
  set(IMPLOT_DIR "${CMAKE_CURRENT_SOURCE_DIR}/external/implot")
  if(NOT EXISTS "${IMGUI_DIR}/imgui.h" OR NOT EXISTS "${IMPLOT_DIR}/implot.h")
    message(FATAL_ERROR "Faltan evoviz/external/imgui o implot: correr evoviz/setup_ubuntu.sh")
  endif()
  add_library(evoviz_imgui STATIC
      ${IMGUI_DIR}/imgui.cpp ${IMGUI_DIR}/imgui_draw.cpp ${IMGUI_DIR}/imgui_tables.cpp ${IMGUI_DIR}/imgui_widgets.cpp
      ${IMGUI_DIR}/backends/imgui_impl_glfw.cpp ${IMGUI_DIR}/backends/imgui_impl_opengl3.cpp
      ${IMPLOT_DIR}/implot.cpp ${IMPLOT_DIR}/implot_items.cpp)
  # BEFORE: el tarball de MuJoCo trae su propio imgui.h/implot.h en include/ y debe quedar detrás de los clones
  target_include_directories(evoviz_imgui BEFORE PUBLIC ${IMGUI_DIR} ${IMPLOT_DIR})
  target_link_libraries(evoviz_imgui PUBLIC glfw OpenGL::GL)
  target_compile_options(evoviz_imgui PRIVATE -w)
  add_executable(evoviz src/app.cpp)
  target_include_directories(evoviz BEFORE PRIVATE ${IMGUI_DIR} ${IMPLOT_DIR})
  target_link_libraries(evoviz PRIVATE evoviz_core evoviz_imgui)
endif()
