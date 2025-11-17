
#!/bin/bash
conda create --name track_eval python=3.7 # Some compatibility issues with python versions >3.8
conda activate track_eval
pip install -r requirements.txt # I removed pycocotools version from requirements.txt because there was some issues


curl https://omnomnom.vision.rwth-aachen.de/data/TrackEval/data.zip --output /scratch/hhjs/data/track_eval/data.zip
unzip /scratch/hhjs/data/track_eval/data.zip -d /scratch/hhjs/data/track_eval/
rm /scratch/hhjs/data/track_eval/data.zip

python scripts/run_kitti.py \
--GT_FOLDER /scratch/hhjs/data/track_eval/data/gt/kitti/kitti_2d_box_train/ \
--TRACKERS_FOLDER /scratch/hhjs/data/track_eval/data/trackers/kitti/kitti_2d_box_train/ \


python scripts/run_mot_challenge.py \
--GT_FOLDER /scratch/hhjs/data/track_eval/data/gt/mot_challenge/ \
--TRACKERS_FOLDER /scratch/hhjs/data/track_eval/data/trackers/mot_challenge/ 

# Launch after creating the new metric :

python scripts/run_mot_challenge.py \
--GT_FOLDER /scratch/hhjs/data/track_eval/data/gt/mot_challenge/ \
--TRACKERS_FOLDER /scratch/hhjs/data/track_eval/data/trackers/mot_challenge/ \
--METRICS MaxSim
