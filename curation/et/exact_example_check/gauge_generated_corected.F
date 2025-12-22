C $Header$

#include "cctk.h"
#include "cctk_Parameters.h"
#include "cctk_Arguments.h"
#include "cctk_Functions.h"

      subroutine Exact__gauge(CCTK_ARGUMENTS)

      implicit none

      DECLARE_CCTK_ARGUMENTS
      DECLARE_CCTK_PARAMETERS
      DECLARE_CCTK_FUNCTIONS

      integer i,j,k
      integer nx,ny,nz

      logical set_lapse, set_dtlapse, set_shift, set_dtshift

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

      LOGICAL is_initial_slice, is_later_slice
C     are we on the initial slice or some later slice?
C     n.b. the logical expressions later in this function involving
C          these flags below would be *so* much nicer if Fortran
C          grokked C-style conditional expressions... :) :)
      is_initial_slice = cctk_iteration .eq. 0
      is_later_slice   = cctk_iteration .ne. 0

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



C
C     Set lapse and/or shift?
C
      if ( is_initial_slice ) then
         set_lapse   = CCTK_Equals(initial_lapse,   "exact").ne.0
         set_shift   = CCTK_Equals(initial_shift,   "exact").ne.0
         set_dtlapse = CCTK_Equals(initial_dtlapse, "exact").ne.0
         set_dtshift = CCTK_Equals(initial_dtshift, "exact").ne.0
      end if
      if ( is_later_slice ) then
         set_lapse   = CCTK_Equals(lapse_evolution_method, "exact").ne.0
         set_shift   = CCTK_Equals(shift_evolution_method, "exact").ne.0
         set_dtlapse = CCTK_Equals(dtlapse_evolution_method, "exact").ne.0
         set_dtshift = CCTK_Equals(dtshift_evolution_method, "exact").ne.0
      end if

      if ( set_lapse .or. set_shift .or. set_dtlapse .or. set_dtshift) then

CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC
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

CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC

      else
         call CCTK_WARN(1,'Exact__gauge has been called without doing anything')
      end if

      return
      end