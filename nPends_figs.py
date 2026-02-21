# -*- coding: utf-8 -*-
"""
load a file of mass coordinates and
create a figure for each time step
"""

from numpy import sin, cos
from scipy.integrate import solve_ivp
from matplotlib.animation import FuncAnimation
import numpy as np
import matplotlib.pyplot as plt
import time
import os



def creEachTimeFig(param, mat_xy, mat_tone):
    
    N_mass  = param[0]
    G       = param[1]
    L_list  = param[2]
    M_list  = param[3]
    dt      = param[6]
    
    filepath = param[7]
    filename = param[8]
    toneDiv  = param[9]
    
    size_mat = mat_xy.shape
    N_pend = int((size_mat[1]-1)/(2*N_mass))
    
    pend  = {}
    mass  = {}
    vline = {}
    varea = {}
    hline = {}
    
    toneUnit = np.sum(L_list)*2/(2*toneDiv-1)
    
    # plot initialization
    fig, ax = plt.subplots(figsize=(32,18))
    
    fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
    plt.gca().spines['left'].set_visible(False)
    plt.gca().spines['right'].set_visible(False)
    plt.gca().spines['top'].set_visible(False)
    plt.gca().spines['bottom'].set_visible(False)
    plt.tick_params(labelbottom=False, labelleft=False, labelright=False, labeltop=False, bottom=False, left=False, right=False, top=False)
    
    plt.yticks(np.arange(-(toneDiv+1), toneDiv+1, 1)*toneUnit)
    plt.axis('tight')
    
    # ax.set_xlim(-1.6*(L1+L2), 1.6*(L1+L2))
    # ax.set_ylim(-1.1*(L1+L2), 0.7*(L1+L2))
    ax.set_aspect('equal')
    ax.grid(axis="y", color="white")
    ax.set_facecolor('lightgray')
    
    # get maximul height of mass2 and set plot range
    ymax_unitN = 0
    ymax_mass = int(np.ceil(np.max(mat_xy[:, 2::2])/toneUnit)+toneDiv)
    ymax_unitN = np.max((ymax_unitN, ymax_mass))
    
    
    ymax = max((0, ymax_unitN-toneDiv))
    if (toneDiv+ymax+2)*toneUnit*16/9/2 < np.sum(L_list)*1.1:
        ax.set_xlim(-np.sum(L_list)*1.1, np.sum(L_list)*1.1)
        dylim = (2*1.1*np.sum(L_list)*9/16 - (toneDiv+ymax+2)*toneUnit)/2
        ax.set_ylim(-(toneDiv+1)*toneUnit-dylim, (ymax+1)*toneUnit+dylim)
    else:
        ax.set_ylim(-(toneDiv+1)*toneUnit, (ymax+1)*toneUnit)
        ax.set_xlim(-(toneDiv+ymax+2)*toneUnit*16/9/2, (toneDiv+ymax+2)*toneUnit*16/9/2)
    
    
    # color map
    cm = plt.get_cmap('jet')
    
    for ibar in range(toneDiv*2+10):
        varea[ibar] = ax.axhspan((ibar-toneDiv-5)*toneUnit, (ibar-toneDiv-4)*toneUnit, color="gray", alpha=0.0, zorder=1)
        vline[ibar], = ax.plot([0, 0], [(ibar-toneDiv-5)*toneUnit, (ibar-toneDiv-4)*toneUnit], '-', alpha=0.5, linewidth=2, color="white", zorder=50)
        hline[ibar], = ax.plot([-2.0*np.sum(L_list), 2.0*np.sum(L_list)], [(ibar-toneDiv-4)*toneUnit, (ibar-toneDiv-4)*toneUnit], '-', alpha=0.5, linewidth=2, color="white", zorder=50)
    
    for n in range(N_pend):
        
        # plot center
        mass0 = ax.plot([0], [0], 'o', markersize=20, color='black', zorder=200-n*10-6)
        
        pend[n] = {}
        mass[n] = {}
        
        for i_mass in range(N_mass):
            # plot link
            pend[n][i_mass], = ax.plot([], [], '-', linewidth=5, color='black', zorder=200-n*10-5)
            
            # plot mass
            if i_mass+1 == N_mass:
                mass[n][i_mass], = ax.plot([], [], 'o', markersize=M_list[i_mass]*5, color='black', markerfacecolor=cm((n+1/2)/N_pend), zorder=200-n*10-1)
            else:
                mass[n][i_mass], = ax.plot([], [], 'o', markersize=M_list[i_mass]*5, color='black', markerfacecolor="dimgrey", zorder=200-n*10-3)
                
    lightFlg = np.zeros((N_pend, toneDiv*2+10))
    
    for idx in range(size_mat[0]):
        
        print("\rfigure creating ... %05d/%05d" % (idx+1, size_mat[0]), end='')
        
        # loop for number of pendulumns
        for n in range(N_pend):
            
            # coordinates
            coords_list = mat_xy[idx, n*2*N_mass+1:(n+1)*2*N_mass+1]
            coords = np.zeros((N_mass+1, 2))
            coords[1:, :] = coords_list.reshape((N_mass, 2))
            
            for i_mass in range(N_mass):
                
                pend[n][i_mass].set_data(coords[[i_mass, i_mass+1], 0], coords[[i_mass, i_mass+1], 1])
                mass[n][i_mass].set_data(coords[i_mass+1, 0], coords[i_mass+1, 1])
                
            if mat_xy[idx, 0] in mat_tone[n][:, 0]:
                lightFlg[n, int(mat_tone[n][mat_tone[n][:, 0]==mat_xy[idx, 0], 1][0])+5] = 10
            
            
        for ibar in range(lightFlg.shape[1]):
            if any(lightFlg[:, ibar] > 0):
                
                n = np.where(lightFlg[:, ibar] == max(lightFlg[:, ibar]))[0]
                
                if len(n) > 1:
                    n = n[0]
                
                varea[ibar].set_color(cm((n+1/2)/N_pend))
                varea[ibar].set_alpha(max(lightFlg[:, ibar])/10*8/10)
                vline[ibar].set_color(cm((n+1/2)/N_pend))
                vline[ibar].set_alpha(max(lightFlg[:, ibar])/10*8/10)
            else:
                varea[ibar].set_color("gray")
                varea[ibar].set_alpha(0.0)
                vline[ibar].set_color("white")
                vline[ibar].set_alpha(0.5)
                
            
        plt.savefig("%s\\%s\\fig_%05d.png" % (filepath, filename, idx))
        # plt.savefig("%s\\%s\\fig_%05d.svg" % (filepath, filename, idx))
        
        for ii in range(lightFlg.shape[0]):
            for jj in range(lightFlg.shape[1]):
                if lightFlg[ii, jj] > 0:
                    lightFlg[ii, jj] = lightFlg[ii, jj] - 1
        
    plt.close()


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
 
    param = [N_mass, G, L_list, M_list, N_pend, t_end, dt, filepath, filename, toneDiv, N_scale]
    
    # load result matrix
    mat_xy   = np.loadtxt("%s\\%s\\nPends_coords.csv" % (filepath, filename), delimiter=',')
    mat_tone = {}
    for ii in range(N_pend):
        mat_tone[ii] = np.loadtxt("%s\\%s\\nPends_toneTiming_%02d.csv" % (filepath, filename, ii), delimiter=',')
    
    param = [N_mass, G, L_list, M_list, N_pend, t_end, dt, filepath, filename, toneDiv, N_scale]
    
    creEachTimeFig(param, mat_xy, mat_tone)