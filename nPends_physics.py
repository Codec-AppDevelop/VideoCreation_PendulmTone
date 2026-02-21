# -*- coding: utf-8 -*-
"""
solve equations of motion of double pendulumn and 
output a file of calculated coordinates
"""

from numpy import sin, cos
from scipy.integrate import solve_ivp
import numpy as np
import os

# equations of motion
def derivs(t, state, G, L_list, M_list):
    
    dstate = np.zeros_like(state)
    
    # state : theta1, omega1, theta2, omega2, ..., omega-n [deg, deg/s,...]
    # L_list : L1, L2, ..., Ln
    # M_list : M1, M2, ..., Mn
    
    n = int(len(state)/2)
    
    A = np.zeros((n, n))
    B = np.zeros((n, n))
    
    x = state[0::2]
    v = state[1::2]
    
    for i in range(n):
       for j in range(n):
           for k in range(max(i,j),n):
               A[i,j] = A[i,j] + M_list[k]
               B[i,j] = B[i,j] + M_list[k]
               
           if i == j:
               A[i,j] = A[i,j] * L_list[j]
               B[i,j] = B[i,j] * G * np.sin(np.radians(x[i]))
           else:
               A[i,j] = A[i,j] * L_list[j] * np.cos(np.radians(x[i]-x[j]))
               B[i,j] = B[i,j] * L_list[j] * np.radians(v[j])**2 * np.sin(np.radians(x[i]-x[j]))
    
    e = np.ones((1, n)) * -1
    
    domega = np.linalg.inv(A) @ B @ e.T
    
    dstate[0::2] = state[1::2]
    dstate[1::2] = np.degrees(domega.T)
    
    return dstate

# generator
def coordsTrans(sol, L_list):
    
    th = sol.y[0::2]
    tn_np = np.array(th).T
    n  = tn_np.shape[1]
    
    x  = np.zeros_like(tn_np)
    y  = np.zeros_like(tn_np)
    
    x[:,0] = L_list[0]*sin(np.radians(tn_np[:, 0]))
    y[:,0] = L_list[0]*cos(np.radians(tn_np[:, 0]))*-1
    
    for i in range(n-1):
        
        x[:,i+1] = L_list[i+1]*sin(np.radians(tn_np[:, i+1]))    + x[:,i]
        y[:,i+1] = L_list[i+1]*cos(np.radians(tn_np[:, i+1]))*-1 + y[:,i]
    
    resMat = np.zeros((tn_np.shape[0], n*2))
    resMat[:, 0::2] = x
    resMat[:, 1::2] = y
    
    return resMat


def solveNPendsEqn(param):
    
    # variables
    N_mass  = param[0]
    G       = param[1]
    L_list  = param[2]
    M_list  = param[3]
    N_pend  = param[4]
    
    dt_div = 10
    
    # time settings
    t_span = [0.0, param[5]]
    dt = param[6]
    t = np.arange(t_span[0], t_span[1], dt/dt_div)
    
    filepath = param[7]
    filename = param[8]
    
    # initial conditions
    state = np.tile([90, 0], N_mass)
    
    # matrix for save coordinates
    mat_xy = np.zeros((int(np.ceil((t_span[1])/dt)), N_pend*2*N_mass+1))
    mat_xy[:, 0] = t[0::dt_div]
    
    # loop for N_pend times
    for n in range(N_pend):
        M_list[N_mass-1] = M_list[N_mass-1] * (1 + 0.01*n)
        
        # solving equations of motion
        sol = solve_ivp(derivs, t_span, state, method="RK23", t_eval=t, args=(G, L_list, M_list))
        
        coordsTrans_full = coordsTrans(sol, L_list)
        mat_xy[:, n*2*N_mass+1:n*2*N_mass+1+2*N_mass] = coordsTrans_full[0::dt_div, :]
    
    np.savetxt("%s\\%s\\nPends_coords.csv" % (filepath, filename), mat_xy, delimiter=',')
    
    return mat_xy


if __name__ == "__main__":
    
    # variables
    N_mass  = 1
    G       = 9.8    # gravity acceleration [m/s^2]
    L_list  = [1]
    M_list  = [30, 30]
    N_pend  = 1      # number of pendulums
    
    filepath = ".\\"                # path to create result folder
    filename = "nPends_tone_tmp"  # name of result folder/file
    
    t_end = 30      # end of simulation [s]
    dt = 0.02       # simulation step [s]
    
    toneDiv = 12                                # division number within L1+L2 length
    N_scale = 0             # scale number, see dblPends_tone.py
 
    param = [N_mass, G, L_list, M_list, N_pend, t_end, dt, filepath, filename, toneDiv, N_scale]
    
    if not os.path.exists("%s\\%s" % (filepath, filename)):
        os.mkdir("%s\\%s" % (filepath, filename))
                
    solveNPendsEqn(param)