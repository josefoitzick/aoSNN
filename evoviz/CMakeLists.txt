# evoviz: visor de la evolución (carpeta propia en la raíz del repositorio; se compila desde neat-snn/CMakeLists.txt con -DNEAT_BUILD_EVOVIZ=ON, porque usa su biblioteca `neat`).
# Núcleo sin OpenGL (campaña, repetición, escena, video): se compila en cualquier máquina y tiene pruebas sin pantalla.
# GUI (GLFW + ImGui + ImPlot): -DEVOVIZ_GUI=ON (por defecto); necesita libglfw3-dev y los clones de evoviz/external/ (setup_ubuntu.sh).
add_library(evoviz_core STATIC src/campaign.cpp src/replay.cpp src/diag.cpp src/scene.cpp src/video.cpp src/proc.cpp src/library.cpp src/story.cpp src/tabla.cpp src/graficos.cpp
            src/tesis.cpp src/imagen.cpp)
target_include_directories(evoviz_core PUBLIC src)
target_link_libraries(evoviz_core PUBLIC neat)
# EVOVIZ_ROOT = carpeta neat-snn (modelos, calibraciones, runs_cluster); EVOVIZ_DIR = esta carpeta (tipografías, herramientas)
target_compile_definitions(evoviz_core PUBLIC EVOVIZ_ROOT="${CMAKE_SOURCE_DIR}" EVOVIZ_DIR="${CMAKE_CURRENT_SOURCE_DIR}")

add_executable(evoviz_readckpt tests/read_ckpt.cpp)
target_link_libraries(evoviz_readckpt PRIVATE evoviz_core)
add_executable(evoviz_replay tests/replay_test.cpp)
target_link_libraries(evoviz_replay PRIVATE evoviz_core)
# Biblioteca (catálogo, descargas por SSH) sin pantalla
add_executable(evoviz_lib tests/library_test.cpp)
target_link_libraries(evoviz_lib PRIVATE evoviz_core)
# Diagnóstico en texto, sin pantalla (sirve en el cluster): por qué falla o funciona cada campeón
add_executable(evoviz_diag src/diag_main.cpp)
target_link_libraries(evoviz_diag PRIVATE evoviz_core)

# Pestaña «Tesis», sin pantalla: leer tesis.json aunque venga incompleto, no perder las notas del autor, buscar y copiar tablas
add_executable(evoviz_tesis tests/tesis_test.cpp)
target_link_libraries(evoviz_tesis PRIVATE evoviz_core)

# Episodios de la pantalla «Explicar» (historia/tray/*.bin), sin pantalla
add_executable(evoviz_historia src/story_main.cpp)
target_link_libraries(evoviz_historia PRIVATE evoviz_core)
# Episodios de todas las corridas de la tabla de la tesis (Biblioteca y Estudio), sin pantalla
add_executable(evoviz_tabla src/tabla_main.cpp)
target_link_libraries(evoviz_tabla PRIVATE evoviz_core)

set(EVOVIZ_EXT "${CMAKE_CURRENT_SOURCE_DIR}/external")
# evoviz estaba antes en neat-snn/evoviz: si los clones de imgui e implot siguen allí (no se versionan), se usan desde ahí
if(NOT EXISTS "${EVOVIZ_EXT}/imgui/imgui.h" AND EXISTS "${CMAKE_SOURCE_DIR}/evoviz/external/imgui/imgui.h")
  set(EVOVIZ_EXT "${CMAKE_SOURCE_DIR}/evoviz/external")
endif()
set(IMGUI_DIR "${EVOVIZ_EXT}/imgui")
set(IMPLOT_DIR "${EVOVIZ_EXT}/implot")

# Capturas de la ventana completa sin pantalla (servidores con Mesa): contexto EGL sobre pbuffer, sin GLFW ni cabeceras GL.
#   cmake -S . -B build -DNEAT_BUILD_EVOVIZ=ON -DEVOVIZ_GUI=OFF -DEVOVIZ_SHOT=ON   (necesita los clones de imgui e implot)
option(EVOVIZ_SHOT "Compilar evoviz_shot (capturas sin pantalla con EGL)" OFF)
if(EVOVIZ_SHOT)
  add_executable(evoviz_shot tests/shot.cpp
      ${IMGUI_DIR}/imgui.cpp ${IMGUI_DIR}/imgui_draw.cpp ${IMGUI_DIR}/imgui_tables.cpp ${IMGUI_DIR}/imgui_widgets.cpp
      ${IMGUI_DIR}/backends/imgui_impl_opengl3.cpp ${IMPLOT_DIR}/implot.cpp ${IMPLOT_DIR}/implot_items.cpp)
  target_include_directories(evoviz_shot BEFORE PRIVATE ${IMGUI_DIR} ${IMPLOT_DIR})
  target_link_libraries(evoviz_shot PRIVATE evoviz_core -l:libEGL.so.1 ${CMAKE_DL_LIBS})
  target_compile_options(evoviz_shot PRIVATE -w -O1)      # sólo saca capturas: que compile rápido
endif()

option(EVOVIZ_GUI "Compilar la ventana de evoviz (GLFW + ImGui + ImPlot)" ON)
if(EVOVIZ_GUI)
  find_package(glfw3 3.3 REQUIRED)
  find_package(OpenGL REQUIRED)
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
