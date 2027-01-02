install(
        CODE "
    file(TO_NATIVE_PATH \"\${CMAKE_INSTALL_PREFIX}/5.2/scripts\" _dst)
    file(TO_NATIVE_PATH \"${CMAKE_SOURCE_DIR}/scripts\" _src)
    if(EXISTS \"\${_dst}\")
      file(REMOVE_RECURSE \"\${_dst}\")
    endif()
    execute_process(COMMAND cmd /c mklink /J \"\${_dst}\" \"\${_src}\")
      " COMPONENT scripts
)
