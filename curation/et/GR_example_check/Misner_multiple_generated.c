/*@@
   @file      Misner_multiple.c
   @date      
   @author    Steve Brandt, Carsten Gundlach
   @desc 
      Set up initial data for multiple Misner black holes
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

CCTK_FILEVERSION(CactusEinstein_IDAnalyticBH_Misner_multiple_c)

/*@@
   @routine    Misner_multiple
   @date       
   @author     Steve Brandt, Carsten Gundlach
   @desc 
   Create multiple Misner initial data
   @enddesc 
   @calls     
   @calledby   
   @history 
   @endhistory 
 
 @@*/
void Misner_multiple(CCTK_ARGUMENTS)
{
  DECLARE_CCTK_ARGUMENTS
  DECLARE_CCTK_PARAMETERS

  int i, j, n;
  int npoints;
  CCTK_REAL xx, yy, zz;
  CCTK_REAL psi_val, psi_x, psi_y, psi_z;
  CCTK_REAL psi_xx, psi_xy, psi_xz, psi_yy, psi_yz, psi_zz;
  CCTK_REAL dx_finite = 1.0e-6;
  CCTK_REAL inv_psi;
  CCTK_REAL theta, cos_theta, sin_theta;
  CCTK_REAL bh_x, bh_y, bh_z;
  CCTK_REAL r_bh, sum_psi;
  CCTK_REAL mu_val = mu;
  CCTK_REAL coth_mu, sinh_mu_n;
  CCTK_REAL total_mass = 0.0;
  int make_conformal_derivs = 0;

  CCTK_VInfo(CCTK_THORNSTRING,
             "Setting up multiple Misner initial data with %d black holes", 
             misner_nbh);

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
"Misner_multiple(): impossible value for conformal_storage=\"%s\"!",
                 conformal_storage);
    }
  }      
  else
  {
    *conformal_state = 0;
  }

  /* total number of points on this processor */
  npoints = cctk_lsh[0] * cctk_lsh[1] * cctk_lsh[2];

  coth_mu = cosh(mu_val) / sinh(mu_val);

  /* Calculate total mass */
  for (n = 1; n <= nmax; n++)
  {
    sinh_mu_n = sinh(mu_val * n);
    if (sinh_mu_n > 0.0)
    {
      total_mass += 4.0 * misner_nbh / sinh_mu_n;
    }
  }

  CCTK_VInfo(CCTK_THORNSTRING, "Total ADM mass is %g", total_mass);

  /* Loop over all grid points */
  for(i = 0; i < npoints; i++)
  {
    xx = x[i];
    yy = y[i]; 
    zz = z[i];

    psi_val = 0.0;

    /* Sum over all black holes */
    for (j = 0; j < misner_nbh; j++)
    {
      theta = 2.0 * M_PI * j / misner_nbh;
      cos_theta = cos(theta);
      sin_theta = sin(theta);
      
      bh_x = coth_mu * cos_theta;
      bh_y = coth_mu * sin_theta;
      bh_z = 0.0;

      /* Sum over image charges */
      for (n = -nmax; n <= nmax; n++)
      {
        if (n == 0) continue;
        
        sinh_mu_n = sinh(mu_val * n);
        if (fabs(sinh_mu_n) < epsilon) continue;

        r_bh = sqrt((xx - bh_x) * (xx - bh_x) + 
                    (yy - bh_y) * (yy - bh_y) + 
                    (zz - bh_z + coth_mu * n) * (zz - bh_z + coth_mu * n));

        if (r_bh > epsilon)
        {
          psi_val += 1.0 / (sinh_mu_n * r_bh);
        }
      }
    }

    /* Set conformal factor */
    psi[i] = psi_val;

    /* Set flat metric */
    gxx[i] = 1.0;
    gxy[i] = 0.0;
    gxz[i] = 0.0;
    gyy[i] = 1.0;
    gyz[i] = 0.0;
    gzz[i] = 1.0;

    /* Set zero extrinsic curvature */
    kxx[i] = 0.0;
    kxy[i] = 0.0;
    kxz[i] = 0.0;
    kyy[i] = 0.0;
    kyz[i] = 0.0;
    kzz[i] = 0.0;

    /* Calculate derivatives numerically if needed */
    if(make_conformal_derivs)
    {
      /* First derivatives by finite differencing */
      sum_psi = 0.0;
      for (j = 0; j < misner_nbh; j++)
      {
        theta = 2.0 * M_PI * j / misner_nbh;
        cos_theta = cos(theta);
        sin_theta = sin(theta);
        
        bh_x = coth_mu * cos_theta;
        bh_y = coth_mu * sin_theta;
        bh_z = 0.0;

        for (n = -nmax; n <= nmax; n++)
        {
          if (n == 0) continue;
          
          sinh_mu_n = sinh(mu_val * n);
          if (fabs(sinh_mu_n) < epsilon) continue;

          r_bh = sqrt((xx + dx_finite - bh_x) * (xx + dx_finite - bh_x) + 
                      (yy - bh_y) * (yy - bh_y) + 
                      (zz - bh_z + coth_mu * n) * (zz - bh_z + coth_mu * n));

          if (r_bh > epsilon)
          {
            sum_psi += 1.0 / (sinh_mu_n * r_bh);
          }
        }
      }
      psi_x = (sum_psi - psi_val) / dx_finite;

      sum_psi = 0.0;
      for (j = 0; j < misner_nbh; j++)
      {
        theta = 2.0 * M_PI * j / misner_nbh;
        cos_theta = cos(theta);
        sin_theta = sin(theta);
        
        bh_x = coth_mu * cos_theta;
        bh_y = coth_mu * sin_theta;
        bh_z = 0.0;

        for (n = -nmax; n <= nmax; n++)
        {
          if (n == 0) continue;
          
          sinh_mu_n = sinh(mu_val * n);
          if (fabs(sinh_mu_n) < epsilon) continue;

          r_bh = sqrt((xx - bh_x) * (xx - bh_x) + 
                      (yy + dx_finite - bh_y) * (yy + dx_finite - bh_y) + 
                      (zz - bh_z + coth_mu * n) * (zz - bh_z + coth_mu * n));

          if (r_bh > epsilon)
          {
            sum_psi += 1.0 / (sinh_mu_n * r_bh);
          }
        }
      }
      psi_y = (sum_psi - psi_val) / dx_finite;

      sum_psi = 0.0;
      for (j = 0; j < misner_nbh; j++)
      {
        theta = 2.0 * M_PI * j / misner_nbh;
        cos_theta = cos(theta);
        sin_theta = sin(theta);
        
        bh_x = coth_mu * cos_theta;
        bh_y = coth_mu * sin_theta;
        bh_z = 0.0;

        for (n = -nmax; n <= nmax; n++)
        {
          if (n == 0) continue;
          
          sinh_mu_n = sinh(mu_val * n);
          if (fabs(sinh_mu_n) < epsilon) continue;

          r_bh = sqrt((xx - bh_x) * (xx - bh_x) + 
                      (yy - bh_y) * (yy - bh_y) + 
                      (zz + dx_finite - bh_z + coth_mu * n) * (zz + dx_finite - bh_z + coth_mu * n));

          if (r_bh > epsilon)
          {
            sum_psi += 1.0 / (sinh_mu_n * r_bh);
          }
        }
      }
      psi_z = (sum_psi - psi_val) / dx_finite;

      /* Convert to Cactus convention */
      inv_psi = 1.0 / psi[i];
      psix[i] = psi_x * inv_psi;
      psiy[i] = psi_y * inv_psi;
      psiz[i] = psi_z * inv_psi;

      /* Second derivatives if needed */
      if(*conformal_state > 2)
      {
        /* Simplified second derivatives - set to zero for now */
        psixx[i] = 0.0;
        psixy[i] = 0.0;
        psixz[i] = 0.0;
        psiyy[i] = 0.0;
        psiyz[i] = 0.0;
        psizz[i] = 0.0;
      }
    }
  }
}