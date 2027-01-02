# SPDX-FileCopyrightText: 2026 ALXScalpel Authors
#
# SPDX-License-Identifier: GPL-2.0-or-later

# Pure CMake + Git/Git-LFS library fetching without Python or make.bat.
#
# Can be included from CMakeLists.txt / platform_*.cmake, or invoked directly:
#   cmake -P build_files/cmake/fetch_libraries.cmake
#   cmake -DFORCE=ON -DLIBDIR=lib/windows_x64 -P build_files/cmake/fetch_libraries.cmake

include_guard(GLOBAL)

function(_blender_run_git out_status out_output working_dir)
  set(_cmd ${ARGN})
  execute_process(
    COMMAND ${GIT_EXECUTABLE} ${_cmd}
    WORKING_DIRECTORY "${working_dir}"
    RESULT_VARIABLE _status
    OUTPUT_VARIABLE _stdout
    ERROR_VARIABLE _stderr
    OUTPUT_STRIP_TRAILING_WHITESPACE
    ERROR_STRIP_TRAILING_WHITESPACE
  )
  set(${out_status} "${_status}" PARENT_SCOPE)
  if(_stdout AND _stderr)
    set(${out_output} "${_stdout}\n${_stderr}" PARENT_SCOPE)
  elseif(_stderr)
    set(${out_output} "${_stderr}" PARENT_SCOPE)
  else()
    set(${out_output} "${_stdout}" PARENT_SCOPE)
  endif()
endfunction()

function(blender_fetch_root_lfs source_dir)
  set(_force FALSE)
  if(ARGC GREATER 1 AND ARGV1)
    set(_force TRUE)
  endif()

  set(_startup_blend "${source_dir}/release/datafiles/startup.blend")
  set(_needs_lfs FALSE)
  if(_force)
    set(_needs_lfs TRUE)
  elseif(EXISTS "${_startup_blend}")
    file(SIZE "${_startup_blend}" _startup_size)
    if(_startup_size LESS 1024)
      set(_needs_lfs TRUE)
    endif()
  endif()

  if(NOT _needs_lfs)
    return()
  endif()

  find_program(GIT_EXECUTABLE git)
  if(NOT GIT_EXECUTABLE)
    message(FATAL_ERROR
      "Git executable not found; required to pull Git LFS assets in '${source_dir}'."
    )
  endif()

  message(STATUS "Pulling root Git LFS assets in '${source_dir}'...")
  _blender_run_git(_status _out "${source_dir}" lfs install --skip-repo)
  if(NOT _status EQUAL 0)
    message(FATAL_ERROR "Failed to initialize Git LFS:\n${_out}")
  endif()

  execute_process(
    COMMAND ${GIT_EXECUTABLE} lfs pull
    WORKING_DIRECTORY "${source_dir}"
    RESULT_VARIABLE _status
  )
  if(NOT _status EQUAL 0)
    message(FATAL_ERROR
      "Failed to pull Git LFS assets in '${source_dir}'. "
      "Check your network connection and Git LFS installation."
    )
  endif()
endfunction()

function(blender_fetch_libraries source_dir libdir)
  set(_force FALSE)
  if(ARGC GREATER 2 AND ARGV2)
    set(_force TRUE)
  endif()

  if(NOT EXISTS "${source_dir}/.git" AND NOT EXISTS "${source_dir}/.gitmodules")
    return()
  endif()

  file(TO_CMAKE_PATH "${source_dir}" _src_norm)
  file(TO_CMAKE_PATH "${libdir}" _lib_norm)
  string(REGEX REPLACE "/$" "" _src_norm "${_src_norm}")
  string(REGEX REPLACE "/$" "" _lib_norm "${_lib_norm}")

  # Only manage submodules living under `<source_dir>/lib/`.
  # External user-supplied `-DLIBDIR=...` paths are left untouched.
  string(FIND "${_lib_norm}" "${_src_norm}/lib/" _lib_prefix_pos)
  if(NOT _lib_prefix_pos EQUAL 0)
    return()
  endif()

  file(RELATIVE_PATH _submodule_rel "${_src_norm}" "${_lib_norm}")

  find_program(GIT_EXECUTABLE git)
  if(NOT GIT_EXECUTABLE)
    if(NOT EXISTS "${_lib_norm}/.git")
      message(FATAL_ERROR
        "Git executable not found; cannot initialize pinned libraries at '${_lib_norm}'."
      )
    endif()
    return()
  endif()

  # Confirm this directory is a configured submodule in .gitmodules.
  _blender_run_git(_cfg_status _cfg_out "${_src_norm}"
    config --file .gitmodules --get "submodule.${_submodule_rel}.path"
  )
  if(NOT _cfg_status EQUAL 0 OR "${_cfg_out}" STREQUAL "")
    return()
  endif()

  # Read the pinned commit recorded in the superproject index.
  _blender_run_git(_stage_status _stage_out "${_src_norm}"
    ls-files --stage -- "${_submodule_rel}"
  )
  set(_pinned_commit "")
  if(_stage_status EQUAL 0 AND "${_stage_out}" MATCHES "^160000 ([0-9a-fA-F]+) ")
    set(_pinned_commit "${CMAKE_MATCH_1}")
  endif()

  set(_needs_submodule_update FALSE)
  set(_needs_lfs_pull FALSE)

  if(_force)
    set(_needs_submodule_update TRUE)
    set(_needs_lfs_pull TRUE)
  elseif(NOT EXISTS "${_lib_norm}/.git")
    set(_needs_submodule_update TRUE)
    set(_needs_lfs_pull TRUE)
  else()
    if(_pinned_commit)
      _blender_run_git(_head_status _head_commit "${_lib_norm}" rev-parse HEAD)
      if(NOT _head_status EQUAL 0 OR NOT "${_head_commit}" STREQUAL "${_pinned_commit}")
        set(_needs_submodule_update TRUE)
        set(_needs_lfs_pull TRUE)
      endif()
    endif()

    # Fast check for unsmudged LFS pointers on Windows precompiled libs.
    set(_lfs_sentinel "${_lib_norm}/zlib/lib/libz_st.lib")
    if(EXISTS "${_lfs_sentinel}")
      file(SIZE "${_lfs_sentinel}" _sentinel_size)
      if(_sentinel_size LESS 512)
        set(_needs_lfs_pull TRUE)
      endif()
    endif()
  endif()

  if(NOT _needs_submodule_update AND NOT _needs_lfs_pull)
    if(_pinned_commit)
      string(SUBSTRING "${_pinned_commit}" 0 9 _short_commit)
      message(STATUS "Using pinned libraries at '${_lib_norm}' (${_short_commit})")
    endif()
    return()
  endif()

  _blender_run_git(_lfs_inst_status _lfs_inst_out "${_src_norm}" lfs install --skip-repo)
  if(NOT _lfs_inst_status EQUAL 0)
    message(FATAL_ERROR "Failed to initialize Git LFS:\n${_lfs_inst_out}")
  endif()

  if(_needs_submodule_update)
    if(_pinned_commit)
      string(SUBSTRING "${_pinned_commit}" 0 9 _short_commit)
      message(STATUS "Syncing pinned library submodule '${_submodule_rel}' (${_short_commit})...")
    else()
      message(STATUS "Initializing library submodule '${_submodule_rel}'...")
    endif()

    # Submodules default to `update = none` in .gitmodules; enable only the active platform locally.
    _blender_run_git(_en_status _en_out "${_src_norm}"
      config --local "submodule.${_submodule_rel}.update" checkout
    )
    if(NOT _en_status EQUAL 0)
      message(FATAL_ERROR "Failed to enable submodule '${_submodule_rel}':\n${_en_out}")
    endif()

    # Two-stage checkout: skip LFS smudge during git checkout, then run `git lfs pull`
    # so progress is visible and large downloads can resume cleanly.
    execute_process(
      COMMAND ${CMAKE_COMMAND} -E env GIT_LFS_SKIP_SMUDGE=1
        ${GIT_EXECUTABLE} submodule update --init --progress -- "${_submodule_rel}"
      WORKING_DIRECTORY "${_src_norm}"
      RESULT_VARIABLE _sub_status
    )
    if(NOT _sub_status EQUAL 0)
      message(FATAL_ERROR
        "Failed to update library submodule '${_submodule_rel}'.\n"
        "You can retry manually with:\n"
        "  cmake -P \"${_src_norm}/build_files/cmake/fetch_libraries.cmake\""
      )
    endif()
  endif()

  if(_needs_lfs_pull)
    message(STATUS "Pulling Git LFS binaries in '${_submodule_rel}'...")
    execute_process(
      COMMAND ${GIT_EXECUTABLE} -C "${_lib_norm}" lfs pull
      WORKING_DIRECTORY "${_src_norm}"
      RESULT_VARIABLE _lfs_status
    )
    if(NOT _lfs_status EQUAL 0)
      message(FATAL_ERROR
        "Failed to pull Git LFS files in '${_lib_norm}'.\n"
        "You can retry manually with:\n"
        "  cmake -P \"${_src_norm}/build_files/cmake/fetch_libraries.cmake\""
      )
    endif()
  endif()
endfunction()

# Standalone script mode: `cmake -P build_files/cmake/fetch_libraries.cmake`
if(CMAKE_SCRIPT_MODE_FILE)
  get_filename_component(_repo_root "${CMAKE_CURRENT_LIST_DIR}/../.." ABSOLUTE)

  if(NOT DEFINED FORCE)
    set(FORCE ON)
  endif()

  if(NOT DEFINED LIBDIR OR "${LIBDIR}" STREQUAL "")
    if(CMAKE_HOST_WIN32)
      set(_arch "$ENV{VSCMD_ARG_TGT_ARCH}")
      if("${_arch}" STREQUAL "")
        set(_arch "$ENV{PROCESSOR_ARCHITECTURE}")
      endif()
      string(TOLOWER "${_arch}" _arch_lower)
      if(_arch_lower STREQUAL "arm64")
        set(LIBDIR "${_repo_root}/lib/windows_arm64")
      else()
        set(LIBDIR "${_repo_root}/lib/windows_x64")
      endif()
    elseif(CMAKE_HOST_APPLE)
      if(CMAKE_HOST_SYSTEM_PROCESSOR MATCHES "arm64|aarch64")
        set(LIBDIR "${_repo_root}/lib/macos_arm64")
      else()
        set(LIBDIR "${_repo_root}/lib/macos_x64")
      endif()
    else()
      if(CMAKE_HOST_SYSTEM_PROCESSOR MATCHES "arm64|aarch64")
        set(LIBDIR "${_repo_root}/lib/linux_arm64")
      else()
        set(LIBDIR "${_repo_root}/lib/linux_x64")
      endif()
    endif()
  elseif(NOT IS_ABSOLUTE "${LIBDIR}")
    set(LIBDIR "${_repo_root}/${LIBDIR}")
  endif()

  blender_fetch_root_lfs("${_repo_root}" ${FORCE})
  blender_fetch_libraries("${_repo_root}" "${LIBDIR}" ${FORCE})
endif()
