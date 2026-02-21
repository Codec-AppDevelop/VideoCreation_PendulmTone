# -*- coding: utf-8 -*-
"""
load a file of mass coordinates and
create a sound file

https://gushigo.hatenablog.com/entry/2019/06/09/233442
https://github.com/FluidSynth/fluidsynth/wiki/BuildingWithCMake#building-with-visual-studio-on-windows
"""

from numpy import sin, cos
from scipy.integrate import solve_ivp
import numpy as np
import os
import mido
from mido import Message,MidiFile,MidiTrack,MetaMessage
from midi2audio import FluidSynth

def creSoundFile(param, mat_xy):
    
    scaleList = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], # chromatic scale
                 [0, 2, 4, 6, 8, 10], # whole tone scale
                 [0, 2, 4, 5, 7, 9, 11], # diatonic scale
                 [0, 2, 4, 7, 9],  # major pentatonic
                 [0, 3, 5, 7, 10]] # minor pentatonic
    
    # [N_mass, G, L_list, M_list, N_pend, t_end, dt, filepath, filename, toneDiv, N_scale]
    N_mass   = param[0]
    L_list   = param[2]
    filepath = param[7]
    filename = param[8]
    toneDiv  = param[9]
    N_scale  = param[10]
    
    scale_i = scaleList[N_scale]
    scale = []
    for ii in range(int(np.ceil(2*toneDiv/len(scale_i)))):
        scale = scale + [elem+ii*12 for elem in scale_i]
    
    size_mat = mat_xy.shape
    N_pend = int((size_mat[1]-1)/(N_mass*2))
    
    toneUnit = np.sum(L_list)*2/(2*toneDiv-1)
    
    pnt_cross = {}
    
    fs = FluidSynth(sound_font="D:\\Download\\FluidR3_GM\\FluidR3_GM.sf2")
    
    # midi file initialize
    mid   = MidiFile()
    track = {}
    for itrack in range(N_pend):
        track[itrack] = MidiTrack()
        mid.tracks.append(track[itrack])
        
        # set MIDI sound
        track[itrack].append(Message('program_change', program=0, time=0)) # grand piano
        track[itrack].append(MetaMessage('set_tempo', tempo=mido.bpm2tempo(120))) 
        # 60bpm, 1920tick for one unit -> 1920 / (1/(120/60) *4) = 960 tick/s = 0.96 tick/ms
    
    # loop for number of pendulum
    for n in range(N_pend):
        
        t = mat_xy[1:, 0]
        
        # coordinates of massX
        xX = mat_xy[:, (n+1)*2*N_mass-1]
        yX = mat_xy[:, (n+1)*2*N_mass]
        
        # check the idx that mass2 cross x=0 line
        dxX = xX[0:-1] * xX[1:]
        idx = dxX < 0
        
        t_idx = t[idx]
        yX_tmp = yX[1:]
        y_idx = yX_tmp[idx]
        
        # tone timing matrix
        pnt_cross[n] = np.vstack([t_idx, np.floor(y_idx/toneUnit)+toneDiv]).T
        
        # save the tone timing matrix
        np.savetxt("%s\\%s\\nPends_toneTiming_%02d.csv" % (filepath, filename, n), pnt_cross[n], delimiter=',')
        
        # on
        track[n].append(Message('note_on', note=64+scale[int(pnt_cross[n][0, 1])], velocity=64, time=int(round(pnt_cross[n][0, 0]*1000*0.96))))

        for idx in range(len(t_idx)-1):
            
            idx1 = idx + 1
            
            # off
            track[n].append(Message('note_off', note=64+scale[int(pnt_cross[n][idx1 - 1, 1])], velocity=127, time=int(round((pnt_cross[n][idx1, 0] - pnt_cross[n][idx1-1, 0])*1000*0.96))))
            
            # on
            track[n].append(Message('note_on', note=64+scale[int(pnt_cross[n][idx1, 1])], velocity=64, time=0))
            
        # off
        track[n].append(Message('note_off', note=64+scale[int(pnt_cross[n][idx1, 1])], velocity=127, time=int(500*0.96)))
        
        
    mid.save("%s\\%s\\%s.mdi" % (filepath, filename, filename))
    fs.midi_to_audio("%s\\%s\\%s.mdi" % (filepath, filename, filename), "%s\\%s\\%s.wav" % (filepath, filename, filename))
    
    return pnt_cross



if __name__ == "__main__":
    
    # variables
    N_mass  = 2
    G       = 9.8    # gravity acceleration [m/s^2]
    L_list  = [3, 3]
    M_list  = [1, 1]
    N_pend  = 1      # number of pendulums
    
    filepath = ".\\"                # path to create result folder
    filename = "nPends_tone_tmp"  # name of result folder/file
    
    t_end = 30      # end of simulation [s]
    dt = 0.02       # simulation step [s]
    
    toneDiv = 12                                # division number within L1+L2 length
    N_scale = 0             # scale number, see dblPends_tone.py
 
    # load result matrix
    mat_xy = np.loadtxt("%s\\%s\\nPends_coords.csv" % (filepath, filename), delimiter=',')
    
    param = [N_mass, G, L_list, M_list, N_pend, t_end, dt, filepath, filename, toneDiv, N_scale]
    
    creSoundFile(param, mat_xy)