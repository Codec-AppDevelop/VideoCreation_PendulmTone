# -*- coding: utf-8 -*-
"""
Created on Tue Dec 29 23:51:44 2020

@author: kl0ou
"""

import nPends_physics
import nPends_tone
import nPends_figs
import nPends_codes
import numpy as np
import subprocess
import glob
import time
import shutil
import glob
import os

def main():

    filepath = "..\\res"                            # path to create result folder
    N_create = 50

    cnt = 0
    while cnt < N_create:

        rng = np.random.default_rng()

        # number of mass (2~5)
        N_mass = 2 + int(np.ceil(rng.random()*3))

        # randome generator
        rnd_vec = rng.random(2*N_mass+7)

        # variables
        G       = 9.8                               # gravity acceleration [m/s^2]
        L_list = [(0.1+round(rnd_vec[N_mass]*10)/10*0.9) for i_mass in range(N_mass)]
                                                    # length of pendulum [m] 0.1~1, double
        M_list = [10 + round(rnd_vec[i_mass+N_mass+1]*10)/10*90 for i_mass in range(N_mass)]
                                                    # mass [kg] 10~100, double
        N_pend  = round(1 + rnd_vec[N_mass*2+1]*4)  # number of pendulums 1~10

        t_end = 60 + round(rnd_vec[N_mass*2+2]*4)*60
                                                    # end of simulation [s] 30s~5m
        dt = 0.01                                   # simulation step [s]

        toneDiv = 12                                # division number within L1+L2 length
        N_scale = 3                                 # scale number, see dblPends_tone.py
        code_pattern = round(0 + rnd_vec[N_mass*2+3]*6) # 0 ~ 6
        code_tempo   = round(6 + rnd_vec[N_mass*2+4]*12)*10 # 60 ~ 180 bpm (by 10 bpm)
        code_swing   = round(50 + rnd_vec[N_mass*2+5]*17)/100 # 0.5 ~ 0.67 (by 0.1)
        code_idx     = round(0 + rnd_vec[N_mass*2+6]*3) # 0 ~ 3

        filename_head = "%dlink_%dpends_%.1fmin_" % (N_mass, N_pend, t_end/60)
        folders = glob.glob("{}\\{}*\\".format(filepath, filename_head))
        if len(folders) > 0:
            fileNo = [int(ifolder.replace(filename_head, "").replace(filepath, "").replace("\\", "")) for ifolder in folders]
            iiExist = max(fileNo)
        else:
            iiExist = 0

        filename = "%s%05d" % (filename_head, iiExist+1)
        if not os.path.exists("%s\\%s" % (filepath, filename)):
            os.mkdir("%s\\%s" % (filepath, filename))

        param = [N_mass,
                 G,
                 L_list,
                 M_list,
                 N_pend,
                 t_end,
                 dt,
                 filepath,
                 filename,
                 toneDiv,
                 N_scale,
                 code_pattern,
                 code_tempo,
                 code_swing,
                 code_idx]

        # save parameters
        with open("%s\\%s\\nPends_param.csv" % (filepath, filename),"w") as o:
            print(*param, sep=",", file=o)


        # try:

        # solve equation of motion and output the result as a csv file
        mat_xy = nPends_physics.solveNPendsEqn(param)

        # create tone timing files as csv and create a sound file
        mat_tone = nPends_tone.creSoundFile(param, mat_xy)

        # create code file
        nPends_codes.export_code_files(param)
        nPends_codes.mix_wavfiles(param)

        # create figure
        nPends_figs.creEachTimeFig(param, mat_xy, mat_tone)


        cmdStr = r'ffmpeg -r {} -i {}\{}\fig_%05d.png -vcodec libx264 -pix_fmt yuv420p -r {} {}\{}\{}.avi'.format(int(1/dt), filepath, filename, int(1/dt), filepath, filename, filename)
        subprocess.run(cmdStr, shell=True)

        time.sleep(0.01)

        cmdStr = r'ffmpeg -i {}\{}\{}.avi -i {}\{}\{}.wav -c:v copy -c:a aac -b:a 256k -map 0:v:0 -map 1:a:0 -shortest {}\{}\{}.mp4'.format(filepath, filename, filename, filepath, filename, filename, filepath, filename, filename)
        subprocess.run(cmdStr, shell=True)

        time.sleep(0.01)

        figList = glob.glob("%s\\%s\\*.png" % (filepath, filename))
        for fig in figList:
            os.remove(fig)

        cnt = cnt + 1

        # except Exception as e:

        #     print(e)

        #     if os.path.exists("%s\\%s" % (filepath, filename)):
        #         if not os.path.exists("%s\\%s\\%s.mp4" % (filepath, filename, filename)):
        #             shutil.rmtree("%s\\%s" % (filepath, filename))
        #     time.sleep(10)


if __name__ == "__main__":
    main()

