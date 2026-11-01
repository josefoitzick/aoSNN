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

add_library(neat STATIC
    src/genome.cpp
    src/genome_io.cpp
    src/operators.cpp
    src/selector.cpp
    src/controller.cpp
    src/env_cartpole.cpp
    src/env_pendulum.cpp
    src/env_acrobot.cpp
    src/env_popgym.cpp
    src/lunar_sim.cpp
    src/env_lunar.cpp
    src/population.cpp
)
target_include_directories(neat PUBLIC include ${SNN_DIR}/external/rl-tools/include)
target_link_libraries(neat PUBLIC snn_core box2d OpenMP::OpenMP_CXX)

add_executable(neat_snn src/main.cpp)
target_link_libraries(neat_snn PRIVATE neat CLI11::CLI11)

# Validación de la física de LunarLander contra Gymnasium (trazas en tests/data/, ver tools_lunar_dump_trace.py)
add_executable(validate_lunar tests/validate_lunar_vs_gym.cpp)
target_link_libraries(validate_lunar PRIVATE neat)
