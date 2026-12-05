camera1 reference view for the "pick ornament from mat and hang it on the tree" imitation-learning task.
FINAL start-state reference saved 2026-12-05: all 8 ornaments on the mat, tree empty, follower arm folded.
Older references kept: camera1_reference_prev_*.jpg (earlier camera positions, do NOT use).

Camera : SNAP U2  /dev/v4l/by-id/usb-HFSD-231214-J_SNAP_U2-video-index0
Topic  : /camera1/image_raw/compressed   640x480 @ ~30 Hz (usb_cam, mjpeg2rgb)
Launch : ros2 launch open_manipulator_bringup camera_usb_cam.launch.py name:=camera1 \
         video_device:=/dev/v4l/by-id/usb-HFSD-231214-J_SNAP_U2-video-index0
Rules  : - do not move the camera, tree or mat during data collection
         - before each session compare a live frame with camera1_reference.jpg; if the view shifted,
           re-align the camera or store the new data as a separate dataset
         - vary the ornament positions a little between episodes
         - keep people/objects out of the frame during demonstrations
