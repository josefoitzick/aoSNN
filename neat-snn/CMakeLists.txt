cmake_minimum_required(VERSION 3.16)
project(neat_snn VERSION 0.1 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -Wall -Wextra")
set(CMAKE_CXX_FLAGS_RELEASE "-O3 -march=native")

# Simulador SNN del compañero: se compila sólo el núcleo (neuron + network),
# sin depender de su CMake ni de sus demás targets.
set(SNN_DIR "${CMAKE_SOURCE_DIR}/../snn-simulator" CACHE PATH "Ruta a snn-simulator")

find_package(OpenMP REQUIRED)
find_package(CLI11 CONFIG REQUIRED)

# Box2D 2.3 para LunarLander: exactamente la fuente C++ que envuelve pybox2d (la que usa Gymnasium), para que el puerto
# coincida paso a paso con la librería (Box2D 2.4 cambió el solver de límites de la junta revoluta y diverge).
#   git clone --depth 1 https://github.com/pybox2d/pybox2d external/pybox2d
if(NOT EXISTS "${CMAKE_SOURCE_DIR}/external/pybox2d/Box2D/Box2D.h")
  message(FATAL_ERROR "Falta external/pybox2d: git clone --depth 1 https://github.com/pybox2d/pybox2d external/pybox2d")
endif()
file(GLOB_RECURSE BOX2D_SOURCES CONFIGURE_DEPENDS "${CMAKE_SOURCE_DIR}/external/pybox2d/Box2D/*.cpp")
add_library(box2d STATIC ${BOX2D_SOURCES})
target_include_directories(box2d SYSTEM PUBLIC "${CMAKE_SOURCE_DIR}/external/pybox2d" "${CMAKE_SOURCE_DIR}/third_party/pybox2d_shim")  # shim de Python.h
target_compile_options(box2d PRIVATE -w)

add_library(snn_core STATIC
    ${SNN_DIR}/src/core/neuron.cpp
    ${SNN_DIR}/src/core/network.cpp
)
target_include_directories(snn_core PUBLIC ${SNN_DIR}/include)

# MuJoCo (InvertedDoublePendulum-v5): librería precompilada, no versionada.
#   curl -sSL https://github.com/google-deepmind/mujoco/releases/download/3.17.0/mujoco-3.17.0-linux-x86_64.tar.gz | tar xz -C external && mv external/mujoco-3.17.0 external/mujoco
set(MUJOCO_DIR "${CMAKE_SOURCE_DIR}/external/mujoco" CACHE PATH "Raíz de MuJoCo (include/ y lib/)")
if(NOT EXISTS "${MUJOCO_DIR}/include/mujoco/mujoco.h")
  message(FATAL_ERROR "Falta ${MUJOCO_DIR}: ver scripts_cluster_setup.sh (tarball mujoco-3.17.0-linux-x86_64)")
endif()
add_library(mujoco SHARED IMPORTED)
file(GLOB MUJOCO_SO "${MUJOCO_DIR}/lib/libmujoco.so.*")
list(GET MUJOCO_SO 0 MUJOCO_SO)
set_target_properties(mujoco PROPERTIES IMPORTED_LOCATION "${MUJOCO_SO}" INTERFACE_INCLUDE_DIRECTORIES "${MUJOCO_DIR}/include")

add_library(neat STATIC
    src/genome.cpp
    src/genome_io.cpp
    src/operators.cpp
    src/selector.cpp
    src/controller.cpp
    src/fast_net.cpp
    src/env_cartpole.cpp
    src/env_pendulum.cpp
    src/env_acrobot.cpp
    src/env_popgym.cpp
    src/lunar_sim.cpp
    src/env_lunar.cpp
    src/mujoco_idp.cpp
    src/env_mjidp.cpp
    src/mujoco_hopper.cpp
    src/env_mjhopper.cpp
    src/mujoco_walker.cpp
    src/env_mjwalker.cpp
    src/mujoco_ant.cpp
    src/env_mjant.cpp
    src/mujoco_gym.cpp
    src/env_mjgym.cpp
    src/mujoco_dmc.cpp
    src/env_dmc.cpp
    src/env_neutro.cpp
    src/population.cpp
    src/env_factory.cpp
)
target_include_directories(neat PUBLIC include ${SNN_DIR}/external/rl-tools/include)
target_link_libraries(neat PUBLIC snn_core box2d mujoco OpenMP::OpenMP_CXX)
target_compile_definitions(neat PRIVATE NEAT_SOURCE_DIR="${CMAKE_SOURCE_DIR}")
set(CMAKE_BUILD_RPATH "${MUJOCO_DIR}/lib")   # el binario encuentra libmujoco.so sin LD_LIBRARY_PATH

add_executable(neat_snn src/main.cpp)
# Auditoría de los selectores AOS sobre un bandido sintético
add_executable(test_selectors tests/test_selectors.cpp)
target_link_libraries(test_selectors PRIVATE neat)

# ¿El motor rápido da los mismos números que el simulador, bit a bit? Correrlo en cada máquina nueva.
add_executable(test_fast_net EXCLUDE_FROM_ALL tests/test_fast_net.cpp)
target_link_libraries(test_fast_net PRIVATE neat)
target_link_libraries(neat_snn PRIVATE neat CLI11::CLI11)

# Validación de la física de LunarLander contra Gymnasium (trazas en tests/data/, ver tools_lunar_dump_trace.py)
add_executable(validate_lunar tests/validate_lunar_vs_gym.cpp)
target_link_libraries(validate_lunar PRIVATE neat)

# Validación de InvertedDoublePendulum-v5 contra Gymnasium/MuJoCo (trazas en tests/data/, ver tools_mjidp_dump_trace.py)
add_executable(validate_mjidp tests/validate_mjidp_vs_gym.cpp)
target_link_libraries(validate_mjidp PRIVATE neat)

add_executable(validate_mjhopper tests/validate_mjhopper_vs_gym.cpp)
target_link_libraries(validate_mjhopper PRIVATE neat)

add_executable(validate_mjwalker tests/validate_mjwalker_vs_gym.cpp)
target_link_libraries(validate_mjwalker PRIVATE neat)

add_executable(validate_mjant tests/validate_mjant_vs_gym.cpp)
target_link_libraries(validate_mjant PRIVATE neat)

add_executable(validate_mjgym tests/validate_mjgym_vs_gym.cpp)
target_link_libraries(validate_mjgym PRIVATE neat)
add_executable(validate_dmc tests/validate_dmc_vs_dmc.cpp)
target_link_libraries(validate_dmc PRIVATE neat)

# Visualizador raylib (opcional, necesita pantalla y las dependencias X11 de raylib; ver viz/README.md)
option(NEAT_BUILD_VIZ "Compilar neat_viz (raylib)" OFF)
if(NEAT_BUILD_VIZ)
  find_package(raylib 5 QUIET)
  if(NOT raylib_FOUND)
    if(NOT EXISTS "${CMAKE_SOURCE_DIR}/external/raylib/CMakeLists.txt")
      message(FATAL_ERROR "Falta external/raylib: git clone --depth 1 --branch 5.5 https://github.com/raysan5/raylib external/raylib")
    endif()
    set(BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
    add_subdirectory(external/raylib EXCLUDE_FROM_ALL)
  endif()
  add_executable(neat_viz viz/neat_viz.cpp)
  target_link_libraries(neat_viz PRIVATE neat raylib CLI11::CLI11)
endif()

# evoviz: visor de la evolución (MuJoCo + GLFW + ImGui); vive en ../evoviz (raíz del repositorio), ver su README.md. El núcleo sin GL se compila siempre que se active.
option(NEAT_BUILD_EVOVIZ "Compilar evoviz" OFF)
if(NEAT_BUILD_EVOVIZ)
  add_subdirectory(${CMAKE_CURRENT_SOURCE_DIR}/../evoviz evoviz)   # los binarios siguen quedando en build/evoviz/
endif()
