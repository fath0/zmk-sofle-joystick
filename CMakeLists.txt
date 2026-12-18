# Custom right-hand nice!view screen. See Kconfig and src/nice_view/.
if(CONFIG_EYELASH_NICE_VIEW_CUSTOM_ART)
  target_sources(app PRIVATE
    src/nice_view/status_screen.c
    src/nice_view/peripheral_status.c
    src/nice_view/util.c
    src/nice_view/bolt.c
    src/nice_view/art.c
  )
endif()
