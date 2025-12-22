/*@@
   @file      Misner_standard.c
   @date      
   @author    Joan Masso, Ed Seidel, Karen Camarda
   @desc 
      Set up initial data for two Misner black holes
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

CCTK_FILEVERSION(CactusEinstein_IDAnalyticBH_Misner_standard_c)

/*@@
   @routine    Misner_standard
   @date       
   @author     Joan Masso, Ed Seidel, Karen Camarda
   @desc 
   Create Misner Initial data for two black holes
   @enddesc 
   @calls     
   @calledby   
   @history 
   @endhistory 
@@*/
void Misner_standard(CCTK_ARGUMENTS)
{
  DECLARE_CCTK_ARGUMENTS
  DECLARE_CCTK_PARAMETERS

  int i, n;
  int npoints;
  CCTK_REAL xx, yy, zz;
  CCTK_REAL r1, r2;
  CCTK_REAL psi_val;
  CCTK_REAL coth_val, csch_val;
  CCTK_REAL tmp1, tmp2;
  CCTK_REAL mu_val = mu;
  CCTK_REAL adm_mass = 0.0;
  CCTK_REAL inv_psi;
  int make_conformal_derivs = 0;

  CCTK_VInfo(CCTK_THORNSTRING,
             "Setting up Misner initial data for two black holes");
  CCTK_VInfo(CCTK_THORNSTRING,
             "Misner parameter mu = %g", mu_val);
  CCTK_VInfo(CCTK_THORNSTRING,
             "Number of terms in series nmax = %d", nmax);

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
"Misner_standard(): impossible value for conformal_storage=\"%s\"!",
                 conformal_storage);
    }
  }      
  else
  {
    *conformal_state = 0;
  }

  /* Calculate ADM mass */
  for (n = 1; n <= nmax; n++)
  {
    adm_mass += 4.0 / sinh(mu_val * n);
  }
  
  CCTK_VInfo(CCTK_THORNSTRING,
             "ADM mass of Misner data = %g", adm_mass);

  for(i = 0; i < npoints; i++)
  {
    xx = x[i];
    yy = y[i];
    zz = z[i];

    psi_val = 1.0;

    /* Sum over n from -nmax to nmax, excluding n=0 */
    for (n = -nmax; n <= nmax; n++)
    {
      if (n == 0) continue;

      coth_val = cosh(mu_val * n) / sinh(mu_val * n);
      csch_val = 1.0 / sinh(mu_val * n);

      r1 = sqrt(xx*xx + yy*yy + (zz + coth_val)*(zz + coth_val));
      
      if (r1 < epsilon)
        r1 = epsilon;

      psi_val += fabs(csch_val) / r1;
    }

    /* Set conformal factor */
    psi[i] = psi_val;

    /* Set metric to flat conformal metric */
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

    /* Calculate derivatives if needed */
    if (make_conformal_derivs)
    {
      CCTK_REAL dpsi_dx = 0.0, dpsi_dy = 0.0, dpsi_dz = 0.0;
      CCTK_REAL d2psi_dxx = 0.0, d2psi_dxy = 0.0, d2psi_dxz = 0.0;
      CCTK_REAL d2psi_dyy = 0.0, d2psi_dyz = 0.0, d2psi_dzz = 0.0;
      CCTK_REAL dr1_dx, dr1_dy, dr1_dz;
      CCTK_REAL d2r1_dxx, d2r1_dxy, d2r1_dxz, d2r1_dyy, d2r1_dyz, d2r1_dzz;
      CCTK_REAL r1_3;

      for (n = -nmax; n <= nmax; n++)
      {
        if (n == 0) continue;

        coth_val = cosh(mu_val * n) / sinh(mu_val * n);
        csch_val = 1.0 / sinh(mu_val * n);

        r1 = sqrt(xx*xx + yy*yy + (zz + coth_val)*(zz + coth_val));
        
        if (r1 < epsilon)
          r1 = epsilon;

        r1_3 = r1 * r1 * r1;

        /* First derivatives of r1 */
        dr1_dx = xx / r1;
        dr1_dy = yy / r1;
        dr1_dz = (zz + coth_val) / r1;

        /* First derivatives of psi */
        dpsi_dx -= csch_val * dr1_dx / (r1 * r1);
        dpsi_dy -= csch_val * dr1_dy / (r1 * r1);
        dpsi_dz -= csch_val * dr1_dz / (r1 * r1);

        if (*conformal_state > 2)
        {
          /* Second derivatives of r1 */
          d2r1_dxx = (1.0 - xx*xx/(r1*r1)) / r1;
          d2r1_dxy = -xx*yy / r1_3;
          d2r1_dxz = -xx*(zz + coth_val) / r1_3;
          d2r1_dyy = (1.0 - yy*yy/(r1*r1)) / r1;
          d2r1_dyz = -yy*(zz + coth_val) / r1_3;
          d2r1_dzz = (1.0 - (zz + coth_val)*(zz + coth_val)/(r1*r1)) / r1;

          /* Second derivatives of psi */
          d2psi_dxx += csch_val * (2.0*dr1_dx*dr1_dx/r1_3 - d2r1_dxx/(r1*r1));
          d2psi_dxy += csch_val * (2.0*dr1_dx*dr1_dy/r1_3 - d2r1_dxy/(r1*r1));
          d2psi_dxz += csch_val * (2.0*dr1_dx*dr1_dz/r1_3 - d2r1_dxz/(r1*r1));
          d2psi_dyy += csch_val * (2.0*dr1_dy*dr1_dy/r1_3 - d2r1_dyy/(r1*r1));
          d2psi_dyz += csch_val * (2.0*dr1_dy*dr1_dz/r1_3 - d2r1_dyz/(r1*r1));
          d2psi_dzz += csch_val * (2.0*dr1_dz*dr1_dz/r1_3 - d2r1_dzz/(r1*r1));
        }
      }

      /* Cactus convention for conformal factor derivatives */
      inv_psi = 1.0 / psi[i];

      psix[i] = dpsi_dx * inv_psi;
      psiy[i] = dpsi_dy * inv_psi;
      psiz[i] = dpsi_dz * inv_psi;

      if (*conformal_state > 2)
      {
        psixx[i] = d2psi_dxx * inv_psi;
        psixy[i] = d2psi_dxy * inv_psi;
        psixz[i] = d2psi_dxz * inv_psi;
        psiyy[i] = d2psi_dyy * inv_psi;
        psiyz[i] = d2psi_dyz * inv_psi;
        psizz[i] = d2psi_dzz * inv_psi;
      }
    }
  }

  /* Set lapse to Cadez if requested */
  if (CCTK_Equals(initial_lapse,"cadez"))
  {
    for(i = 0; i < npoints; i++)
    {
      alp[i] = pow(psi[i], -2.0);
    }
  }

  // actually update the metric
  for(i = 0; i < npoints; i++)
  {
    gxx[i] = psi[i] * psi[i] * psi[i] * psi[i];
    gyy[i] = gxx[i];
    gzz[i] = gxx[i];
  }
}