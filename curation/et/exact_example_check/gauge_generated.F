C $Header$

#include "cctk.h"
#include "cctk_Parameters.h"
#include "cctk_Arguments.h"
#include "cctk_Functions.h"

      subroutine Exact__gauge(CCTK_ARGUMENTS)

      implicit none

      DECLARE_CCTK_ARGUMENTS
      DECLARE_CCTK_PARAMETERS

      integer i,j,k
      integer nx,ny,nz

      CCTK_REAL 
     $     gxxjunk, gyyjunk, gzzjunk, 
     $     gxyjunk, gyzjunk, gxzjunk,
     $     kxxjunk, kyyjunk, kzzjunk, 
     $     kxyjunk, kyzjunk, kxzjunk,
     $     dxgxxjunk, dxgyyjunk, dxgzzjunk, 
     $     dxgxyjunk, dxgyzjunk, dxgxzjunk,
     $     dygxxjunk, dygyyjunk, dygzzjunk, 
     $     dygxyjunk, dygyzjunk, dygxzjunk,
     $     dzgxxjunk, dzgyyjunk, dzgzzjunk, 
     $     dzgxyjunk, dzgyzjunk, dzgxzjunk,
     $     axjunk, ayjunk, azjunk, 
     $     bxxjunk, bxyjunk, bxzjunk, 
     $     byxjunk, byyjunk, byzjunk, 
     $     bzxjunk, bzyjunk, bzzjunk
      CCTK_REAL
     $     exact_psi,
     $     exact_psix, exact_psiy, exact_psiz,
     $     exact_psixx, exact_psiyy, exact_psizz,
     $     exact_psixy, exact_psiyz, exact_psixz

C     Grid parameters.

      nx = cctk_lsh(1)
      ny = cctk_lsh(2)
      nz = cctk_lsh(3)

C     Initialize the psi of exact
C     (also to tell the models about the conformal_state)
      if (conformal_state .ne. 0) then
        exact_psi = 1.0D0
      else
        exact_psi = 0.0D0
      end if
      exact_psix = 0.0D0
      exact_psiy = 0.0D0
      exact_psiz = 0.0D0
      exact_psixx = 0.0D0
      exact_psiyy = 0.0D0
      exact_psizz = 0.0D0
      exact_psixy = 0.0D0
      exact_psiyz = 0.0D0
      exact_psixz = 0.0D0

C     Set lapse and/or shift from exact solution

      do k=1,nz
         do j=1,ny
            do i=1,nx

               call Exact__Bona_Masso_data(
     $              decoded_exact_model,
     $              x(i,j,k), y(i,j,k), z(i,j,k), cctk_time,
     $              gxxjunk, gyyjunk, gzzjunk,
     $              gxyjunk, gyzjunk, gxzjunk,
     $              kxxjunk, kyyjunk, kzzjunk,
     $              kxyjunk, kyzjunk, kxzjunk,
     $              exact_psi,
     $              exact_psix, exact_psiy, exact_psiz,
     $              exact_psixx, exact_psiyy, exact_psizz,
     $              exact_psixy, exact_psiyz, exact_psixz,
     $              dxgxxjunk, dxgyyjunk, dxgzzjunk,
     $              dxgxyjunk, dxgyzjunk, dxgxzjunk,
     $              dygxxjunk, dygyyjunk, dygzzjunk,
     $              dygxyjunk, dygyzjunk, dygxzjunk,
     $              dzgxxjunk, dzgyyjunk, dzgzzjunk,
     $              dzgxyjunk, dzgyzjunk, dzgxzjunk,
     $              alp(i,j,k), dtalp(i,j,k),
     $              axjunk, ayjunk, azjunk,
     $              betax(i,j,k), betay(i,j,k), betaz(i,j,k),
     $              dtbetax(i,j,k), dtbetay(i,j,k), dtbetaz(i,j,k),
     $              bxxjunk, bxyjunk, bxzjunk,
     $              byxjunk, byyjunk, byzjunk,
     $              bzxjunk, bzyjunk, bzzjunk)

            end do
         end do
      end do

      return
      end