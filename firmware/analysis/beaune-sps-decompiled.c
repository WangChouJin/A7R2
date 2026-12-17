/* ===== TARGET 0x8013dbe4 =====
Function: FUN_8013dbe4 @ 8013dbe4
Direct callers:
*/

void FUN_8013dbe4(undefined4 param_1,int param_2)

{
  FUN_8013c7f0(param_1,1,8);
                    /* WARNING: Subroutine does not return */
  FUN_8013cb30(param_1,*(undefined1 *)(param_2 + 0x51c));
}


/* ===== TARGET 0x8013d3a0 =====
Function: FUN_8013d3a0 @ 8013d3a0
Direct callers:
*/

void FUN_8013d3a0(uint param_1,uint *param_2,uint *param_3)

{
  uint uVar1;
  
LAB_8013d3c0:
  FUN_8013c878();
  do {
    if ((int)*param_2 < 0) {
      FUN_8013c878(param_1,(*param_2 & 0x7fffffff) >> 0x17,8);
      if ((*param_2 & 0x7f800000) == 0x7f800000) {
        FUN_8013c878(param_1,*(ushort *)(param_2 + 1),0x10);
        FUN_8013c878(param_1,*(ushort *)((int)param_2 + 6),0x10);
        FUN_8013d2e0();
        return;
      }
      uVar1 = param_2[2];
    }
    else {
      uVar1 = param_2[2];
    }
    FUN_8013c878(param_1,uVar1 >> 0x1f,1);
    uVar1 = param_2[2];
    if ((int)uVar1 < 0) {
      FUN_8013c878(param_1,(uVar1 & 0x7fffffff) >> 0x1e,1);
      FUN_8013c878();
      param_1 = 0;
      do {
        FUN_8013d130();
        uVar1 = *param_3;
        param_1 = param_1 + 1;
LAB_8013d324:
      } while (param_1 <= uVar1);
      FUN_8013c878();
      FUN_8013c878();
      FUN_8013c878();
LAB_8013d374:
      FUN_8013c878();
      return;
    }
    FUN_8013c878(param_1,(uVar1 & 0x3fffffff) >> 0x1d,1);
    if ((param_2[2] & 0x20000000) == 0) {
      uVar1 = *param_2;
    }
    else {
      FUN_8013c878(param_1,(param_2[2] & 0x1fffffff) >> 0x1a,3);
      FUN_8013c878(param_1,(param_2[2] & 0x3ffffff) >> 0x19,1);
      FUN_8013c878(param_1,*(byte *)(param_2 + 2) & 1,1);
      if ((param_2[2] & 0x1000000) != 0) {
        FUN_8013c878(param_1,(param_2[2] & 0xffffff) >> 0x10,8);
        FUN_8013c878(param_1,*(undefined1 *)((int)param_2 + 10),8);
        uVar1 = FUN_8013c878(param_1,*(undefined1 *)((int)param_2 + 0xb),8);
        goto LAB_8013d324;
      }
      uVar1 = *param_2;
    }
    FUN_8013c878(param_1,(uVar1 & 0x7fffff) >> 0x16,1);
    if ((*param_2 & 0x400000) != 0) {
                    /* WARNING: Subroutine does not return */
      FUN_8013cb30(param_1,param_2[3]);
    }
    FUN_8013c878(param_1,(*param_2 & 0x3fffff) >> 0x15,1);
    if ((*param_2 & 0x200000) != 0) {
      FUN_8013c878(param_1,param_2[5],0x20);
      FUN_8013c878(param_1,param_2[6],0x20);
      FUN_8013c878(param_1,(*param_2 & 0x1fffff) >> 0x14,1);
      goto LAB_8013d374;
    }
    FUN_8013c878(param_1,(*param_2 & 0xfffff) >> 0x13,1);
    if ((*param_2 & 0x80000) != 0) {
      FUN_8013d198(param_1,param_2 + 0x16,param_3);
      FUN_8013d39c();
      return;
    }
    FUN_8013c878(param_1,(*param_2 & 0x7ffff) >> 0x12,1);
    uVar1 = *param_2;
    if ((uVar1 & 0x40000) != 0) break;
    if ((uVar1 & 0xfffff) >> 0x12 == 0) {
      FUN_8013c878(param_1,*(ushort *)param_2 & 1,1);
      FUN_8013c878(param_1,(*param_2 & 0xffff) >> 0xf,1);
      if ((*param_2 & 0x8000) != 0) {
        FUN_8013c878(param_1,param_2[7],1);
                    /* WARNING: Subroutine does not return */
        FUN_8013cb30(param_1,param_2[8]);
      }
      return;
    }
    FUN_8013c878(param_1,(uVar1 & 0x3ffff) >> 0x11,1);
  } while( true );
  FUN_8013d198(param_1,param_2 + 0xe,param_3);
  goto LAB_8013d3c0;
}


/* ===== TARGET 0x8013dff0 =====
Function: FUN_8013dff0 @ 8013dff0
Direct callers:
*/

void FUN_8013dff0(undefined4 param_1,int param_2)

{
  uint uVar1;
  int iVar2;
  int iVar3;
  
  iVar3 = param_2 + 0x778;
  uVar1 = *(uint *)(param_2 + 0x60c) & 0xf000;
  if (((uVar1 != 0x2000 && uVar1 != 0x7000) && (uVar1 != 0x4000 && uVar1 != 0x9000)) &&
     (iVar2 = -(*(int *)(param_2 + 0x628) >> 0x1f), FUN_8013c878(param_1,iVar2,1), iVar2 != 0)) {
    FUN_8013de70(param_1,param_2 + 0x768);
    FUN_8013df5c();
    return;
  }
  uVar1 = *(uint *)(param_2 + 0x60c) & 0xf000;
  if ((uVar1 == 0x1000 || uVar1 == 0x6000) &&
     (iVar2 = -((*(int *)(param_2 + 0x628) << 1) >> 0x1f), FUN_8013c878(param_1,iVar2,1), iVar2 != 0
     )) {
    FUN_8013de70(param_1);
                    /* WARNING: Subroutine does not return */
    FUN_8013cb4c(param_1,*(undefined1 *)(iVar3 + 1));
  }
  return;
}


