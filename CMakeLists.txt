<<<<<<< HEAD
# Custom right-hand nice!view screen. See Kconfig and src/nice_view/.
if(CONFIG_EYELASH_NICE_VIEW_CUSTOM_ART)
  target_sources(app PRIVATE
    src/nice_view/status_screen.c
    src/nice_view/peripheral_status.c
    src/nice_view/util.c
    src/nice_view/bolt.c
    src/nice_view/art.c
  )
=======
# SPDX-License-Identifier: MIT

if(CONFIG_EYELASH_DEBOUNCE_ADJUST)
  target_sources(app PRIVATE
    src/debounce/eyelash_debounce.c
    src/behaviors/behavior_debounce_adjust.c
  )
  target_include_directories(app PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)
  # Intercept every kscan driver's debounce update and substitute the runtime
  # value instead of the compile-time one, without patching ZMK itself.
  target_link_options(app PRIVATE "-Wl,--wrap=zmk_debounce_update")
>>>>>>> origin/main
endif()
