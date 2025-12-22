#include "cctk.h"
#include "cctk_Parameters.h"
#include "cctk_Arguments.h"
#include "cctk_Functions.h"

extern "C" void SourceTerms(CCTK_ARGUMENTS);
extern "C" void SourceTermsM(CCTK_ARGUMENTS);
extern "C" void SourceTermsAM(CCTK_ARGUMENTS);

void SourceTerms(CCTK_ARGUMENTS)
{
  DECLARE_CCTK_ARGUMENTS;
  DECLARE_CCTK_PARAMETERS;
  
  const int nx = cctk_lsh[0];
  const int ny = cctk_lsh[1]; 
  const int nz = cctk_lsh[2];
  
  const CCTK_REAL dx = CCTK_DELTA_SPACE(0);
  const CCTK_REAL dy = CCTK_DELTA_SPACE(1);
  const CCTK_REAL dz = CCTK_DELTA_SPACE(2);
  
  const CCTK_REAL idx = 1.0 / dx;
  const CCTK_REAL idy = 1.0 / dy;
  const CCTK_REAL idz = 1.0 / dz;
  
  for(int k = GRHydro_stencil; k < nz - GRHydro_stencil; k++)
  {
    for(int j = GRHydro_stencil; j < ny - GRHydro_stencil; j++)
    {
      for(int i = GRHydro_stencil; i < nx - GRHydro_stencil; i++)
      {
        const int index = CCTK_GFINDEX3D(cctkGH, i, j, k);
        
        const CCTK_REAL sqrtdet = sqrt(gxx[index] * (gyy[index] * gzz[index] - gyz[index] * gyz[index]) +
                                      gxy[index] * (gyz[index] * gxz[index] - gxy[index] * gzz[index]) +
                                      gxz[index] * (gxy[index] * gyz[index] - gyy[index] * gxz[index]));
        
        const CCTK_REAL det = sqrtdet * sqrtdet;
        
        const CCTK_REAL uxx = (gyy[index] * gzz[index] - gyz[index] * gyz[index]) / det;
        const CCTK_REAL uxy = (gxz[index] * gyz[index] - gxy[index] * gzz[index]) / det;
        const CCTK_REAL uxz = (gxy[index] * gyz[index] - gxz[index] * gyy[index]) / det;
        const CCTK_REAL uyy = (gxx[index] * gzz[index] - gxz[index] * gxz[index]) / det;
        const CCTK_REAL uyz = (gxy[index] * gxz[index] - gxx[index] * gyz[index]) / det;
        const CCTK_REAL uzz = (gxx[index] * gyy[index] - gxy[index] * gxy[index]) / det;
        
        CCTK_REAL dx_alp, dy_alp, dz_alp;
        CCTK_REAL dx_betax, dx_betay, dx_betaz;
        CCTK_REAL dy_betax, dy_betay, dy_betaz;
        CCTK_REAL dz_betax, dz_betay, dz_betaz;
        CCTK_REAL dx_gxx, dx_gxy, dx_gxz, dx_gyy, dx_gyz, dx_gzz;
        CCTK_REAL dy_gxx, dy_gxy, dy_gxz, dy_gyy, dy_gyz, dy_gzz;
        CCTK_REAL dz_gxx, dz_gxy, dz_gxz, dz_gyy, dz_gyz, dz_gzz;
        
        if(sources_spatial_order == 2)
        {
          dx_alp = 0.5 * (alp[CCTK_GFINDEX3D(cctkGH, i+1, j, k)] - alp[CCTK_GFINDEX3D(cctkGH, i-1, j, k)]) * idx;
          dy_alp = 0.5 * (alp[CCTK_GFINDEX3D(cctkGH, i, j+1, k)] - alp[CCTK_GFINDEX3D(cctkGH, i, j-1, k)]) * idy;
          dz_alp = 0.5 * (alp[CCTK_GFINDEX3D(cctkGH, i, j, k+1)] - alp[CCTK_GFINDEX3D(cctkGH, i, j, k-1)]) * idz;
          
          dx_betax = 0.5 * (betax[CCTK_GFINDEX3D(cctkGH, i+1, j, k)] - betax[CCTK_GFINDEX3D(cctkGH, i-1, j, k)]) * idx;
          dx_betay = 0.5 * (betay[CCTK_GFINDEX3D(cctkGH, i+1, j, k)] - betay[CCTK_GFINDEX3D(cctkGH, i-1, j, k)]) * idx;
          dx_betaz = 0.5 * (betaz[CCTK_GFINDEX3D(cctkGH, i+1, j, k)] - betaz[CCTK_GFINDEX3D(cctkGH, i-1, j, k)]) * idx;
          
          dy_betax = 0.5 * (betax[CCTK_GFINDEX3D(cctkGH, i, j+1, k)] - betax[CCTK_GFINDEX3D(cctkGH, i, j-1, k)]) * idy;
          dy_betay = 0.5 * (betay[CCTK_GFINDEX3D(cctkGH, i, j+1, k)] - betay[CCTK_GFINDEX3D(cctkGH, i, j-1, k)]) * idy;
          dy_betaz = 0.5 * (betaz[CCTK_GFINDEX3D(cctkGH, i, j+1, k)] - betaz[CCTK_GFINDEX3D(cctkGH, i, j-1, k)]) * idy;
          
          dz_betax = 0.5 * (betax[CCTK_GFINDEX3D(cctkGH, i, j, k+1)] - betax[CCTK_GFINDEX3D(cctkGH, i, j, k-1)]) * idz;
          dz_betay = 0.5 * (betay[CCTK_GFINDEX3D(cctkGH, i, j, k+1)] - betay[CCTK_GFINDEX3D(cctkGH, i, j, k-1)]) * idz;
          dz_betaz = 0.5 * (betaz[CCTK_GFINDEX3D(cctkGH, i, j, k+1)] - betaz[CCTK_GFINDEX3D(cctkGH, i, j, k-1)]) * idz;
          
          dx_gxx = 0.5 * (gxx[CCTK_GFINDEX3D(cctkGH, i+1, j, k)] - gxx[CCTK_GFINDEX3D(cctkGH, i-1, j, k)]) * idx;
          dx_gxy = 0.5 * (gxy[CCTK_GFINDEX3D(cctkGH, i+1, j, k)] - gxy[CCTK_GFINDEX3D(cctkGH, i-1, j, k)]) * idx;
          dx_gxz = 0.5 * (gxz[CCTK_GFINDEX3D(cctkGH, i+1, j, k)] - gxz[CCTK_GFINDEX3D(cctkGH, i-1, j, k)]) * idx;
          dx_gyy = 0.5 * (gyy[CCTK_GFINDEX3D(cctkGH, i+1, j, k)] - gyy[CCTK_GFINDEX3D(cctkGH, i-1, j, k)]) * idx;
          dx_gyz = 0.5 * (gyz[CCTK_GFINDEX3D(cctkGH, i+1, j, k)] - gyz[CCTK_GFINDEX3D(cctkGH, i-1, j, k)]) * idx;
          dx_gzz = 0.5 * (gzz[CCTK_GFINDEX3D(cctkGH, i+1, j, k)] - gzz[CCTK_GFINDEX3D(cctkGH, i-1, j, k)]) * idx;
          
          dy_gxx = 0.5 * (gxx[CCTK_GFINDEX3D(cctkGH, i, j+1, k)] - gxx[CCTK_GFINDEX3D(cctkGH, i, j-1, k)]) * idy;
          dy_gxy = 0.5 * (gxy[CCTK_GFINDEX3D(cctkGH, i, j+1, k)] - gxy[CCTK_GFINDEX3D(cctkGH, i, j-1, k)]) * idy;
          dy_gxz = 0.5 * (gxz[CCTK_GFINDEX3D(cctkGH, i, j+1, k)] - gxz[CCTK_GFINDEX3D(cctkGH, i, j-1, k)]) * idy;
          dy_gyy = 0.5 * (gyy[CCTK_GFINDEX3D(cctkGH, i, j+1, k)] - gyy[CCTK_GFINDEX3D(cctkGH, i, j-1, k)]) * idy;
          dy_gyz = 0.5 * (gyz[CCTK_GFINDEX3D(cctkGH, i, j+1, k)] - gyz[CCTK_GFINDEX3D(cctkGH, i, j-1, k)]) * idy;
          dy_gzz = 0.5 * (gzz[CCTK_GFINDEX3D(cctkGH, i, j+1, k)] - gzz[CCTK_GFINDEX3D(cctkGH, i, j-1, k)]) * idy;
          
          dz_gxx = 0.5 * (gxx[CCTK_GFINDEX3D(cctkGH, i, j, k+1)] - gxx[CCTK_GFINDEX3D(cctkGH, i, j, k-1)]) * idz;
          dz_gxy = 0.5 * (gxy[CCTK_GFINDEX3D(cctkGH, i, j, k+1)] - gxy[CCTK_GFINDEX3D(cctkGH, i, j, k-1)]) * idz;
          dz_gxz = 0.5 * (gxz[CCTK_GFINDEX3D(cctkGH, i, j, k+1)] - gxz[CCTK_GFINDEX3D(cctkGH, i, j, k-1)]) * idz;
          dz_gyy = 0.5 * (gyy[CCTK_GFINDEX3D(cctkGH, i, j, k+1)] - gyy[CCTK_GFINDEX3D(cctkGH, i, j, k-1)]) * idz;
          dz_gyz = 0.5 * (gyz[CCTK_GFINDEX3D(cctkGH, i, j, k+1)] - gyz[CCTK_GFINDEX3D(cctkGH, i, j, k-1)]) * idz;
          dz_gzz = 0.5 * (gzz[CCTK_GFINDEX3D(cctkGH, i, j, k+1)] - gzz[CCTK_GFINDEX3D(cctkGH, i, j, k-1)]) * idz;
        }
        else
        {
          dx_alp = ((-alp[CCTK_GFINDEX3D(cctkGH, i+2, j, k)] + 8.0 * alp[CCTK_GFINDEX3D(cctkGH, i+1, j, k)] - 
                     8.0 * alp[CCTK_GFINDEX3D(cctkGH, i-1, j, k)] + alp[CCTK_GFINDEX3D(cctkGH, i-2, j, k)]) / 12.0) * idx;
          dy_alp = ((-alp[CCTK_GFINDEX3D(cctkGH, i, j+2, k)] + 8.0 * alp[CCTK_GFINDEX3D(cctkGH, i, j+1, k)] - 
                     8.0 * alp[CCTK_GFINDEX3D(cctkGH, i, j-1, k)] + alp[CCTK_GFINDEX3D(cctkGH, i, j-2, k)]) / 12.0) * idy;
          dz_alp = ((-alp[CCTK_GFINDEX3D(cctkGH, i, j, k+2)] + 8.0 * alp[CCTK_GFINDEX3D(cctkGH, i, j, k+1)] - 
                     8.0 * alp[CCTK_GFINDEX3D(cctkGH, i, j, k-1)] + alp[CCTK_GFINDEX3D(cctkGH, i, j, k-2)]) / 12.0) * idz;
        }
        
        const CCTK_REAL vlowx = gxx[index] * vel[index] + gxy[index] * vel[index + 1] + gxz[index] * vel[index + 2];
        const CCTK_REAL vlowy = gxy[index] * vel[index] + gyy[index] * vel[index + 1] + gyz[index] * vel[index + 2];
        const CCTK_REAL vlowz = gxz[index] * vel[index] + gyz[index] * vel[index + 1] + gzz[index] * vel[index + 2];
        
        const CCTK_REAL t00 = dens[index] * (1.0 + eps[index]) * w_lorentz[index] * w_lorentz[index] - press[index];
        const CCTK_REAL t0x = dens[index] * (1.0 + eps[index]) * w_lorentz[index] * w_lorentz[index] * vlowx;
        const CCTK_REAL t0y = dens[index] * (1.0 + eps[index]) * w_lorentz[index] * w_lorentz[index] * vlowy;
        const CCTK_REAL t0z = dens[index] * (1.0 + eps[index]) * w_lorentz[index] * w_lorentz[index] * vlowz;
        
        const CCTK_REAL txx = dens[index] * (1.0 + eps[index]) * w_lorentz[index] * w_lorentz[index] * vlowx * vlowx + press[index] * gxx[index];
        const CCTK_REAL txy = dens[index] * (1.0 + eps[index]) * w_lorentz[index] * w_lorentz[index] * vlowx * vlowy + press[index] * gxy[index];
        const CCTK_REAL txz = dens[index] * (1.0 + eps[index]) * w_lorentz[index] * w_lorentz[index] * vlowx * vlowz + press[index] * gxz[index];
        const CCTK_REAL tyy = dens[index] * (1.0 + eps[index]) * w_lorentz[index] * w_lorentz[index] * vlowy * vlowy + press[index] * gyy[index];
        const CCTK_REAL tyz = dens[index] * (1.0 + eps[index]) * w_lorentz[index] * w_lorentz[index] * vlowy * vlowz + press[index] * gyz[index];
        const CCTK_REAL tzz = dens[index] * (1.0 + eps[index]) * w_lorentz[index] * w_lorentz[index] * vlowz * vlowz + press[index] * gzz[index];
        
        const CCTK_REAL sumTK = txx * kxx[index] + tyy * kyy[index] + tzz * kzz[index] + 
                               2.0 * (txy * kxy[index] + txz * kxz[index] + tyz * kyz[index]);
        
        const CCTK_REAL halfTdgx = 0.5 * (txx * dx_gxx + tyy * dx_gyy + tzz * dx_gzz + 
                                          2.0 * (txy * dx_gxy + txz * dx_gxz + tyz * dx_gyz));
        const CCTK_REAL halfTdgy = 0.5 * (txx * dy_gxx + tyy * dy_gyy + tzz * dy_gzz + 
                                          2.0 * (txy * dy_gxy + txz * dy_gxz + tyz * dy_gyz));
        const CCTK_REAL halfTdgz = 0.5 * (txx * dz_gxx + tyy * dz_gyy + tzz * dz_gzz + 
                                          2.0 * (txy * dz_gxy + txz * dz_gxz + tyz * dz_gyz));
        
        const CCTK_REAL tau_source = alp[index] * sumTK;
        const CCTK_REAL sx_source = -halfTdgx + t0x * dx_alp / alp[index];
        const CCTK_REAL sy_source = -halfTdgy + t0y * dy_alp / alp[index];
        const CCTK_REAL sz_source = -halfTdgz + t0z * dz_alp / alp[index];
        
        taurhs[index] += tau_source;
        srhs[CCTK_GFINDEX4D(cctkGH, i, j, k, 0)] += sx_source;
        srhs[CCTK_GFINDEX4D(cctkGH, i, j, k, 1)] += sy_source;
        srhs[CCTK_GFINDEX4D(cctkGH, i, j, k, 2)] += sz_source;
      }
    }
  }
}