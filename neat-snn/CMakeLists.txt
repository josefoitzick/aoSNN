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

add_library(snn_core STATIC
    ${SNN_DIR}/src/core/neuron.cpp
    ${SNN_DIR}/src/core/network.cpp
)
target_include_directories(snn_core PUBLIC ${SNN_DIR}/include)

add_library(neat STATIC
    src/genome.cpp
    src/operators.cpp
    src/selector.cpp
    src/controller.cpp
    src/env_cartpole.cpp
    src/env_pendulum.cpp
    src/env_acrobot.cpp
    src/env_popgym.cpp
    src/population.cpp
)
target_include_directories(neat PUBLIC include ${SNN_DIR}/external/rl-tools/include)
target_link_libraries(neat PUBLIC snn_core OpenMP::OpenMP_CXX)

add_executable(neat_snn src/main.cpp)
target_link_libraries(neat_snn PRIVATE neat CLI11::CLI11)
