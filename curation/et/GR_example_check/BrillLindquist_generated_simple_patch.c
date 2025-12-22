/*@@
   @file      BrillLindquist.c
   @date      
   @author    
   @desc 
      Set up initial data for Brill-Lindquist black holes
   @enddesc 
   @version $Header$
 @@*/

#include <stdio.h>
#include <stdlib.h>
#include <math.h>

#include "cctk.h"
#include "cctk_Arguments.h"
#include "cctk_Parameters.h"

#include "IDAnalyticBH.h"

static const char *rcsid = "$Header$";

CCTK_FILEVERSION(CactusEinstein_IDAnalyticBH_BrillLindquist_c)

/*@@
   @routine    BrillLindquist
   @date       
   @author     
   @desc 
   Create Brill-Lindquist Initial data
   @enddesc 
   @calls     
   @calledby   
   @history 
   @endhistory 
 
 @@*/
void BrillLindquist(CCTK_ARGUMENTS)
{
  DECLARE_CCTK_ARGUMENTS
  DECLARE_CCTK_PARAMETERS

  int i;
  int npoints;
  CCTK_REAL xx, yy, zz;
  CCTK_REAL r1, r2, r3, r4;
  CCTK_REAL psi_val;
  CCTK_REAL dx1, dy1, dz1, dx2, dy2, dz2, dx3, dy3, dz3, dx4, dy4, dz4;
  CCTK_REAL dpsi_dx, dpsi_dy, dpsi_dz;
  CCTK_REAL d2psi_dxx, d2psi_dxy, d2psi_dxz, d2psi_dyy, d2psi_dyz, d2psi_dzz;
  CCTK_REAL inv_psi;
  CCTK_REAL tmp1;
  int make_conformal_derivs = 0;

  CCTK_VInfo(CCTK_THORNSTRING,
             "setting up Brill-Lindquist initial data");

  /* total number of points on this processor */
  npoints = cctk_lsh[0] * cctk_lsh[1] * cctk_lsh[2];

  /* Check if we should create and store conformal factor stuff */
  if(CCTK_EQUALS(metric_type, "static conformal"))
  {
    if      (CCTK_EQUALS(conformal_storage,"factor"))
    {
      *conformal_state = 1;
      make_conformal_derivs = 0;
    }
    else if (CCTK_EQUALS(conformal_storage,"factor+derivs"))
    {
      *conformal_state = 2;
      make_conformal_derivs = 1;
    }
    else if (CCTK_EQUALS(conformal_storage,"factor+derivs+2nd derivs"))
    {
      *conformal_state = 3;
      make_conformal_derivs = 1;
    }
    else
    {
      CCTK_VWarn(0, __LINE__, __FILE__, CCTK_THORNSTRING,
"BrillLindquist(): impossible value for conformal_storage=\"%s\"!",
                 conformal_storage);
    }
  }      
  else
  {
    *conformal_state = 0;
  }

  for(i = 0; i < npoints; i++)
  {
    xx = x[i];
    yy = y[i];
    zz = z[i];

    /* Calculate distances from each black hole */
    dx1 = xx - bl_x0_1;
    dy1 = yy - bl_y0_1;
    dz1 = zz - bl_z0_1;
    r1 = sqrt(dx1*dx1 + dy1*dy1 + dz1*dz1);
    if (r1 < epsilon) r1 = epsilon;

    /* Initialize conformal factor */
    psi_val = 1.0 + bl_M_1 / (2.0 * r1);

    /* Initialize derivatives */
    dpsi_dx = -bl_M_1 * dx1 / (2.0 * r1*r1*r1);
    dpsi_dy = -bl_M_1 * dy1 / (2.0 * r1*r1*r1);
    dpsi_dz = -bl_M_1 * dz1 / (2.0 * r1*r1*r1);

    /* Second derivatives for first black hole */
    d2psi_dxx = -bl_M_1 / (2.0 * r1*r1*r1) + 3.0 * bl_M_1 * dx1*dx1 / (2.0 * r1*r1*r1*r1*r1);
    d2psi_dxy = 3.0 * bl_M_1 * dx1*dy1 / (2.0 * r1*r1*r1*r1*r1);
    d2psi_dxz = 3.0 * bl_M_1 * dx1*dz1 / (2.0 * r1*r1*r1*r1*r1);
    d2psi_dyy = -bl_M_1 / (2.0 * r1*r1*r1) + 3.0 * bl_M_1 * dy1*dy1 / (2.0 * r1*r1*r1*r1*r1);
    d2psi_dyz = 3.0 * bl_M_1 * dy1*dz1 / (2.0 * r1*r1*r1*r1*r1);
    d2psi_dzz = -bl_M_1 / (2.0 * r1*r1*r1) + 3.0 * bl_M_1 * dz1*dz1 / (2.0 * r1*r1*r1*r1*r1);

    if (bl_nbh >= 2)
    {
      dx2 = xx - bl_x0_2;
      dy2 = yy - bl_y0_2;
      dz2 = zz - bl_z0_2;
      r2 = sqrt(dx2*dx2 + dy2*dy2 + dz2*dz2);
      if (r2 < epsilon) r2 = epsilon;

      psi_val += bl_M_2 / (2.0 * r2);

      dpsi_dx += -bl_M_2 * dx2 / (2.0 * r2*r2*r2);
      dpsi_dy += -bl_M_2 * dy2 / (2.0 * r2*r2*r2);
      dpsi_dz += -bl_M_2 * dz2 / (2.0 * r2*r2*r2);

      d2psi_dxx += -bl_M_2 / (2.0 * r2*r2*r2) + 3.0 * bl_M_2 * dx2*dx2 / (2.0 * r2*r2*r2*r2*r2);
      d2psi_dxy += 3.0 * bl_M_2 * dx2*dy2 / (2.0 * r2*r2*r2*r2*r2);
      d2psi_dxz += 3.0 * bl_M_2 * dx2*dz2 / (2.0 * r2*r2*r2*r2*r2);
      d2psi_dyy += -bl_M_2 / (2.0 * r2*r2*r2) + 3.0 * bl_M_2 * dy2*dy2 / (2.0 * r2*r2*r2*r2*r2);
      d2psi_dyz += 3.0 * bl_M_2 * dy2*dz2 / (2.0 * r2*r2*r2*r2*r2);
      d2psi_dzz += -bl_M_2 / (2.0 * r2*r2*r2) + 3.0 * bl_M_2 * dz2*dz2 / (2.0 * r2*r2*r2*r2*r2);
    }

    if (bl_nbh >= 3)
    {
      dx3 = xx - bl_x0_3;
      dy3 = yy - bl_y0_3;
      dz3 = zz - bl_z0_3;
      r3 = sqrt(dx3*dx3 + dy3*dy3 + dz3*dz3);
      if (r3 < epsilon) r3 = epsilon;

      psi_val += bl_M_3 / (2.0 * r3);

      dpsi_dx += -bl_M_3 * dx3 / (2.0 * r3*r3*r3);
      dpsi_dy += -bl_M_3 * dy3 / (2.0 * r3*r3*r3);
      dpsi_dz += -bl_M_3 * dz3 / (2.0 * r3*r3*r3);

      d2psi_dxx += -bl_M_3 / (2.0 * r3*r3*r3) + 3.0 * bl_M_3 * dx3*dx3 / (2.0 * r3*r3*r3*r3*r3);
      d2psi_dxy += 3.0 * bl_M_3 * dx3*dy3 / (2.0 * r3*r3*r3*r3*r3);
      d2psi_dxz += 3.0 * bl_M_3 * dx3*dz3 / (2.0 * r3*r3*r3*r3*r3);
      d2psi_dyy += -bl_M_3 / (2.0 * r3*r3*r3) + 3.0 * bl_M_3 * dy3*dy3 / (2.0 * r3*r3*r3*r3*r3);
      d2psi_dyz += 3.0 * bl_M_3 * dy3*dz3 / (2.0 * r3*r3*r3*r3*r3);
      d2psi_dzz += -bl_M_3 / (2.0 * r3*r3*r3) + 3.0 * bl_M_3 * dz3*dz3 / (2.0 * r3*r3*r3*r3*r3);
    }

    if (bl_nbh >= 4)
    {
      dx4 = xx - bl_x0_4;
      dy4 = yy - bl_y0_4;
      dz4 = zz - bl_z0_4;
      r4 = sqrt(dx4*dx4 + dy4*dy4 + dz4*dz4);
      if (r4 < epsilon) r4 = epsilon;

      psi_val += bl_M_4 / (2.0 * r4);

      dpsi_dx += -bl_M_4 * dx4 / (2.0 * r4*r4*r4);
      dpsi_dy += -bl_M_4 * dy4 / (2.0 * r4*r4*r4);
      dpsi_dz += -bl_M_4 * dz4 / (2.0 * r4*r4*r4);

      d2psi_dxx += -bl_M_4 / (2.0 * r4*r4*r4) + 3.0 * bl_M_4 * dx4*dx4 / (2.0 * r4*r4*r4*r4*r4);
      d2psi_dxy += 3.0 * bl_M_4 * dx4*dy4 / (2.0 * r4*r4*r4*r4*r4);
      d2psi_dxz += 3.0 * bl_M_4 * dx4*dz4 / (2.0 * r4*r4*r4*r4*r4);
      d2psi_dyy += -bl_M_4 / (2.0 * r4*r4*r4) + 3.0 * bl_M_4 * dy4*dy4 / (2.0 * r4*r4*r4*r4*r4);
      d2psi_dyz += 3.0 * bl_M_4 * dy4*dz4 / (2.0 * r4*r4*r4*r4*r4);
      d2psi_dzz += -bl_M_4 / (2.0 * r4*r4*r4) + 3.0 * bl_M_4 * dz4*dz4 / (2.0 * r4*r4*r4*r4*r4);
    }

    /* Set conformal factor */
    psi[i] = psi_val;

    /* Set metric to flat */
    gxx[i] = 1.0;
    gxy[i] = 0.0;
    gxz[i] = 0.0;
    gyy[i] = 1.0;
    gyz[i] = 0.0;
    gzz[i] = 1.0;

    /* Set extrinsic curvature to zero */
    kxx[i] = 0.0;
    kxy[i] = 0.0;
    kxz[i] = 0.0;
    kyy[i] = 0.0;
    kyz[i] = 0.0;
    kzz[i] = 0.0;

    /* Set conformal factor derivatives if needed */
    if(make_conformal_derivs)
    {
      inv_psi = 1.0 / psi_val;

      psix[i] = dpsi_dx * inv_psi;
      psiy[i] = dpsi_dy * inv_psi;
      psiz[i] = dpsi_dz * inv_psi;

      if(*conformal_state > 2)
      {
        psixx[i] = d2psi_dxx * inv_psi;
        psixy[i] = d2psi_dxy * inv_psi;
        psixz[i] = d2psi_dxz * inv_psi;
        psiyy[i] = d2psi_dyy * inv_psi;
        psiyz[i] = d2psi_dyz * inv_psi;
        psizz[i] = d2psi_dzz * inv_psi;
      }
    }

    // actually update the metric
    for (i = 0; i < npoints; i++)
    {
      // declare the tmp variable
      CCTK_REAL tmp1;
      tmp1 = psi[i] * psi[i];
      gxx[i] = tmp1 * tmp1;
      gyy[i] = gxx[i];
      gzz[i] = gxx[i];
      gxy[i] = 0.0;
      gxz[i] = 0.0;
      gyz[i] = 0.0;
    }

  }
}