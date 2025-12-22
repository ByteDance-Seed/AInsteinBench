c Schwarzschild spacetime in Eddington-Finkelstein coordinates
c $Header$

#include "cctk.h"
#include "cctk_Arguments.h"
#include "cctk_Parameters.h"

c This is a template for defining a new exact solution.
c Copy this file, rename it, and replace all the places that
c say "template" with appropriate names and code for your solution.

c This subroutine should define the 4-metric g_ab and its inverse g^ab
c for the Schwarzschild spacetime in Eddington-Finkelstein coordinates.

      subroutine Exact__Schwarzschild_EF(
     $     x, y, z, t,
     $     gdtt, gdtx, gdty, gdtz, 
     $     gdxx, gdxy, gdxz, gdyy, gdyz, gdzz,
     $     gutt, gutx, guty, gutz, 
     $     guxx, guxy, guxz, guyy, guyz, guzz,
     $     psi, Tmunu_flag)

      implicit none

c input arguments
      CCTK_REAL x, y, z, t

      DECLARE_CCTK_PARAMETERS

c output arguments
      CCTK_REAL gdtt, gdtx, gdty, gdtz, 
     $          gdxx, gdxy, gdxz, gdyy, gdyz, gdzz
      CCTK_REAL gutt, gutx, guty, gutz, 
     $          guxx, guxy, guxz, guyy, guyz, guzz
      CCTK_REAL psi
      logical   Tmunu_flag

c local variables
      CCTK_REAL r, mass, epsilon
      CCTK_REAL f, finv
      CCTK_REAL rho2, rho, rhoinv
      CCTK_REAL costheta, sintheta, cosphi, sinphi

c get parameters
      mass = Schwarzschild_EF__mass
      epsilon = Schwarzschild_EF__epsilon

c compute spherical coordinates
      rho2 = x*x + y*y
      rho = sqrt(rho2)
      r = sqrt(rho2 + z*z)

c avoid division by zero at origin
      if (r .lt. epsilon) then
         r = epsilon
      end if
      if (rho .lt. epsilon) then
         rho = epsilon
      end if

c compute trigonometric functions
      costheta = z / r
      sintheta = rho / r
      if (rho .gt. epsilon) then
         cosphi = x / rho
         sinphi = y / rho
      else
         cosphi = 1.0d0
         sinphi = 0.0d0
      end if

c compute metric function
      f = 1.0d0 - 2.0d0 * mass / r
      if (abs(f) .lt. epsilon) then
         if (f .ge. 0.0d0) then
            f = epsilon
         else
            f = -epsilon
         end if
      end if
      finv = 1.0d0 / f

c Eddington-Finkelstein coordinates: v = t + r + 2M ln|r/2M - 1|
c The 4-metric in (v,r,theta,phi) coordinates is:
c ds^2 = -f dv^2 + 2 dv dr + r^2 (dtheta^2 + sin^2(theta) dphi^2)
c
c We need to transform to Cartesian coordinates (t,x,y,z)

c covariant metric components in Cartesian coordinates
      gdtt = -f + 2.0d0 * sintheta * cosphi
      gdtx = sintheta * cosphi
      gdty = sintheta * sinphi  
      gdtz = costheta

      gdxx = sintheta * sintheta * cosphi * cosphi + 
     $       r * r * (costheta * costheta * cosphi * cosphi + 
     $               sintheta * sintheta * sinphi * sinphi) / (rho2 + epsilon)
      
      gdxy = sintheta * sintheta * cosphi * sinphi + 
     $       r * r * (costheta * costheta * cosphi * sinphi - 
     $               sintheta * sintheta * cosphi * sinphi) / (rho2 + epsilon)
      
      gdxz = sintheta * costheta * cosphi - 
     $       r * r * costheta * sintheta * cosphi / (rho2 + epsilon)
      
      gdyy = sintheta * sintheta * sinphi * sinphi + 
     $       r * r * (costheta * costheta * sinphi * sinphi + 
     $               sintheta * sintheta * cosphi * cosphi) / (rho2 + epsilon)
      
      gdyz = sintheta * costheta * sinphi - 
     $       r * r * costheta * sintheta * sinphi / (rho2 + epsilon)
      
      gdzz = costheta * costheta + r * r * sintheta * sintheta / (rho2 + epsilon)

c contravariant metric components (inverse metric)
c For Eddington-Finkelstein coordinates, we have:
      gutt = -1.0d0
      gutx = -sintheta * cosphi
      guty = -sintheta * sinphi
      gutz = -costheta

      guxx = finv * sintheta * sintheta * cosphi * cosphi + 
     $       (costheta * costheta * cosphi * cosphi + 
     $        sinphi * sinphi) / (r * r + epsilon)
      
      guxy = finv * sintheta * sintheta * cosphi * sinphi + 
     $       (costheta * costheta * cosphi * sinphi - 
     $        cosphi * sinphi) / (r * r + epsilon)
      
      guxz = finv * sintheta * costheta * cosphi - 
     $       costheta * sintheta * cosphi / (r * r + epsilon)
      
      guyy = finv * sintheta * sintheta * sinphi * sinphi + 
     $       (costheta * costheta * sinphi * sinphi + 
     $        cosphi * cosphi) / (r * r + epsilon)
      
      guyz = finv * sintheta * costheta * sinphi - 
     $       costheta * sintheta * sinphi / (r * r + epsilon)
      
      guzz = finv * costheta * costheta + 
     $       sintheta * sintheta / (r * r + epsilon)

c no conformal factor
      psi = 1.0d0

c no stress-energy tensor
      Tmunu_flag = .false.

      return
      end