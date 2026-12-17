/* ===== TARGET 0x80141fb8 =====
Function: FUN_80141fb8 @ 80141fb8
Direct callers:
  FUN_8013faf0 @ 8013faf0
*/

void FUN_80141fb8(void)

{
  int in_v1;
  short *psStack00000030;
  
  psStack00000030 = *(short **)(in_v1 + 0x20);
                    /* WARNING: Subroutine does not return */
  FUN_801703a0((int)*psStack00000030,0xffffffff);
}


/* ===== TARGET 0x8013fa68 =====
Function: FUN_8013fa68 @ 8013fa68
Direct callers:
  FUN_8013faf0 @ 8013faf0
*/

void FUN_8013fa68(undefined4 *param_1,undefined4 param_2,undefined4 param_3,undefined4 param_4,
                 undefined4 param_5,undefined4 param_6,undefined4 param_7,undefined1 param_8)

{
  undefined4 *puVar1;
  uint uVar2;
  
  uVar2 = 0;
  puVar1 = param_1 + 1;
  do {
    uVar2 = uVar2 + 1;
    *puVar1 = 0;
    puVar1 = puVar1 + 1;
  } while (uVar2 < 0x3c0);
  param_1[0xb43] = param_2;
  param_1[0xb45] = param_3;
  *(undefined1 *)(param_1 + 0xb4a) = param_8;
  param_1[0xb46] = param_5;
  *param_1 = param_1 + 1;
  param_1[0xb47] = param_7;
  param_1[0xb44] = param_4;
  FUN_80142370(param_1,param_6,param_4);
  FUN_80142620(param_1);
  return;
}


/* ===== TARGET 0x80141ce8 =====
Function: FUN_80141ce8 @ 80141ce8
Direct callers:
  FUN_8013faf0 @ 8013faf0
*/

void FUN_80141ce8(int param_1,ushort *param_2,int *param_3)

{
  ushort uVar1;
  ushort uVar2;
  int iVar3;
  uint uVar4;
  int iVar5;
  uint extraout_v1;
  uint uVar6;
  uint uVar7;
  int in_t7;
  uint unaff_s2;
  
  if (*param_3 == 0) {
                    /* WARNING: Subroutine does not return */
    FUN_8000343c(param_1 + 0x75bc,s__NumOfUnusedBits_>__bit_size_____801ed060 + 0x4c,0x5e);
  }
  iVar5 = *(int *)(*param_3 + 4);
  if (*param_2 != 0) {
    FUN_80141a70();
    uVar1 = *param_2;
    if (param_2[2] != 0) {
      FUN_80141a70();
      uVar2 = param_2[2];
      if (param_2[4] != 0) {
        FUN_80141a70();
        iVar5 = iVar5 + -0x80000000 + (uint)uVar1 + (uint)uVar2 + (uint)param_2[4];
        if (param_2[6] != 0) {
          uVar6 = *(uint *)(param_2 + 6) >> 0x10;
          FUN_80141a70();
          uVar7 = *(uint *)(iVar5 + 4);
          uVar4 = extraout_v1;
          if (uVar7 < *(uint *)(uVar6 + 4)) {
            *(uint *)(iVar5 + 0x10) = uVar6;
            *(int *)param_2 = iVar5;
          }
          else {
            iVar3 = *(int *)(uVar6 + 0x10);
            unaff_s2 = uVar6;
            while (iVar3 != 0) {
              uVar4 = *(uint *)(unaff_s2 + 0x10);
              if (uVar7 < *(uint *)(uVar4 + 4)) {
                *(uint *)(iVar5 + 0x10) = uVar4;
                *(int *)(unaff_s2 + 0x10) = iVar5;
                goto LAB_80141b20;
              }
              unaff_s2 = uVar4;
              iVar3 = *(int *)(uVar4 + 0x10);
            }
            *(int *)(unaff_s2 + 0x10) = iVar5;
            uVar4 = uVar4 + uVar6;
          }
LAB_80141b20:
          *(uint *)(uVar7 + 0x520) = *(uint *)(uVar7 + 0x520) & 0xffffe0ff | (uVar4 & 0x1f) << 8;
          *(uint *)(param_2 + 0x290) =
               *(uint *)(param_2 + 0x290) & 0xffffe0ff | ((int)(uVar4 << 0x1b) >> 0x1b & 0x1fU) << 8
          ;
          uVar6 = (int)*(char *)(in_t7 + 0xbb) + unaff_s2 + uVar6;
          *(uint *)(uVar7 + 0x520) = *(uint *)(uVar7 + 0x520) & 0xffffffc1 | (uVar6 & 0x1f) << 1;
          *(uint *)(param_2 + 0x290) =
               *(uint *)(param_2 + 0x290) & 0xffffffc1 |
               ((int)(uVar6 * 0x8000000) >> 0x1b & 0x1fU) << 1;
          FUN_801419c8();
          return;
        }
      }
    }
  }
  return;
}


/* ===== TARGET 0x8013fcbc =====
Function: FUN_8013fcbc @ 8013fcbc
Direct callers:
  FUN_8013faf0 @ 8013faf0
*/

void FUN_8013fcbc(uint param_1,undefined4 param_2,undefined4 param_3,undefined4 param_4)

{
  uint in_v0;
  undefined4 *puVar1;
  undefined4 in_t0;
  undefined1 in_t1;
  undefined4 in_t2;
  undefined4 *unaff_s0;
  int unaff_s2;
  undefined4 in_stack_00000030;
  undefined4 in_stack_00000038;
  
  puVar1 = (undefined4 *)(uint)*(byte *)(unaff_s2 + 0x48);
  while( true ) {
    *puVar1 = 0;
    puVar1 = puVar1 + 1;
    if (in_v0 == 0) break;
    param_1 = param_1 + 1;
    in_v0 = (uint)(param_1 < 0x3c0);
  }
  unaff_s0[0xb43] = param_2;
  unaff_s0[0xb45] = in_t2;
  *(undefined1 *)(unaff_s0 + 0xb4a) = in_t1;
  unaff_s0[0xb46] = in_stack_00000030;
  *unaff_s0 = in_t0;
  unaff_s0[0xb47] = in_stack_00000038;
  unaff_s0[0xb44] = param_4;
  FUN_80142370();
  FUN_80142620();
  return;
}


/* ===== TARGET 0x8013ff9c =====
Function: FUN_8013ff9c @ 8013ff9c
Direct callers:
  FUN_8013faf0 @ 8013faf0
*/

/* WARNING: Removing unreachable block (ram,0x8014000c) */
/* WARNING: Removing unreachable block (ram,0x8013ff7c) */
/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

undefined4 FUN_8013ff9c(undefined4 *param_1)

{
  int iVar1;
  undefined4 uVar2;
  int in_v1;
  int iVar3;
  undefined4 *unaff_s0;
  undefined4 *unaff_s1;
  int unaff_s3;
  undefined4 *unaff_s4;
  int unaff_s6;
  int unaff_s7;
  int unaff_s8;
  int in_stack_00000020;
  
  param_1[5] = 0;
  do {
    *(undefined4 **)(in_v1 + 0xc0) = param_1;
LAB_8013ffa4:
    do {
      iVar1 = unaff_s0[0x32];
LAB_8013ffa8:
      if (iVar1 == 0) {
        if ((int)unaff_s4 < 4) {
          *(undefined4 *)((int)unaff_s4 * 8 + in_stack_00000020) = 0;
          uVar2 = FUN_8013fec4();
          return uVar2;
        }
        iVar1 = unaff_s0[0x32];
LAB_8013ffc8:
        unaff_s4 = &DAT_80200000;
        if (iVar1 == 0) {
          return 1;
        }
        unaff_s1 = &DAT_802075c4;
        while (iVar1 < 1) {
          iVar1 = unaff_s0[0x32];
          if (iVar1 == 0) {
            return 1;
          }
        }
        iVar3 = *(int *)(unaff_s3 + 0x2d5c);
        unaff_s0[0x32] = iVar1 + -1;
        if (iVar3 == 0) {
                    /* WARNING: Subroutine does not return */
          FUN_8000343c(&DAT_802075cc,&DAT_801ed100);
        }
        uVar2 = *(undefined4 *)(iVar3 + 0x10);
        *(undefined4 *)(unaff_s3 + 0x2d5c) = uVar2;
      }
      else {
        if (3 < (int)unaff_s4) {
          iVar1 = unaff_s0[0x32];
          goto LAB_8013ffc8;
        }
        param_1 = (undefined4 *)(unaff_s3 + 0x2d60);
        if (iVar1 != 0) {
          if (*(int *)(unaff_s3 + 0x2d5c) == 0) {
            if (unaff_s6 != 0) {
                    /* WARNING: Subroutine does not return */
              FUN_8000343c(unaff_s8 + 0x75cc,unaff_s7 + -0x2f00,0x46);
            }
            param_1 = (undefined4 *)*unaff_s0;
          }
          else {
            param_1 = (undefined4 *)*unaff_s0;
          }
        }
        uVar2 = *param_1;
      }
      unaff_s4 = (undefined4 *)((int)unaff_s4 + 1);
      param_1 = (undefined4 *)param_1[2];
      *unaff_s1 = uVar2;
      unaff_s1[1] = param_1;
      unaff_s1 = unaff_s1 + 2;
      if ((int)unaff_s0[0x32] < 1) goto LAB_8013ffa4;
      iVar1 = *(int *)(unaff_s3 + 0x2d5c);
      unaff_s0[0x32] = unaff_s0[0x32] + -1;
      if (iVar1 != 0) {
        uVar2 = *(undefined4 *)(iVar1 + 0x10);
        *(undefined4 *)(unaff_s3 + 0x2d5c) = uVar2;
        return uVar2;
      }
      if (unaff_s6 != 0) {
                    /* WARNING: Subroutine does not return */
        FUN_8000343c(unaff_s8 + 0x75cc,unaff_s7 + -0x2f00,0x3d);
      }
      param_1 = (undefined4 *)0x0;
      if (unaff_s0 != (undefined4 *)0xfffffffc) {
        iVar1 = unaff_s0[0x32];
        goto LAB_8013ffa8;
      }
      if (_DAT_00000014 == 0) {
        iVar1 = iRam000000c4;
        goto LAB_8013ffa8;
      }
      _DAT_00000014 = 0;
      in_v1 = 0;
    } while (iRam000000c0 == 0);
  } while( true );
}


/* ===== TARGET 0x8013ffb8 =====
Function: FUN_8013ffb8 @ 8013ffb8
Direct callers:
  FUN_8013faf0 @ 8013faf0
*/

/* WARNING: Removing unreachable block (ram,0x8014000c) */
/* WARNING: Removing unreachable block (ram,0x8013ff7c) */
/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

undefined4 FUN_8013ffb8(undefined4 *param_1)

{
  int iVar1;
  undefined4 uVar2;
  int in_v1;
  int iVar3;
  undefined4 *unaff_s0;
  undefined4 *unaff_s1;
  undefined4 *unaff_s2;
  int unaff_s3;
  undefined4 *unaff_s4;
  undefined4 unaff_s5;
  int unaff_s6;
  int unaff_s7;
  int unaff_s8;
  int in_stack_00000020;
  
code_r0x8013ffb8:
  if ((int)unaff_s4 < 4) {
    param_1 = (undefined4 *)(unaff_s3 + 0x2d60);
    if (in_v1 != 0) {
      if (*(int *)(unaff_s3 + 0x2d5c) == 0) {
        if (unaff_s6 != 0) {
                    /* WARNING: Subroutine does not return */
          FUN_8000343c(unaff_s8 + 0x75cc,unaff_s7 + -0x2f00,0x46);
        }
        param_1 = (undefined4 *)*unaff_s2;
      }
      else {
        param_1 = (undefined4 *)*unaff_s2;
      }
    }
    uVar2 = *param_1;
    goto LAB_8013ff10;
  }
  iVar1 = unaff_s0[0x32];
  do {
    unaff_s4 = &DAT_80200000;
    if (iVar1 == 0) {
      return unaff_s5;
    }
    unaff_s1 = &DAT_802075c4;
    while (iVar1 < 1) {
      iVar1 = unaff_s0[0x32];
      if (iVar1 == 0) {
        return unaff_s5;
      }
    }
    iVar3 = *(int *)(unaff_s3 + 0x2d5c);
    unaff_s0[0x32] = iVar1 + -1;
    if (iVar3 == 0) {
                    /* WARNING: Subroutine does not return */
      FUN_8000343c(&DAT_802075cc,&DAT_801ed100);
    }
    uVar2 = *(undefined4 *)(iVar3 + 0x10);
    *(undefined4 *)(unaff_s3 + 0x2d5c) = uVar2;
LAB_8013ff10:
    unaff_s4 = (undefined4 *)((int)unaff_s4 + 1);
    param_1 = (undefined4 *)param_1[2];
    *unaff_s1 = uVar2;
    unaff_s1[1] = param_1;
    unaff_s1 = unaff_s1 + 2;
    if ((int)unaff_s0[0x32] < 1) {
LAB_8013ffa4:
      in_v1 = unaff_s0[0x32];
    }
    else {
      iVar1 = *(int *)(unaff_s3 + 0x2d5c);
      unaff_s0[0x32] = unaff_s0[0x32] + -1;
      if (iVar1 != 0) {
        uVar2 = *(undefined4 *)(iVar1 + 0x10);
        *(undefined4 *)(unaff_s3 + 0x2d5c) = uVar2;
        return uVar2;
      }
      if (unaff_s6 != 0) {
                    /* WARNING: Subroutine does not return */
        FUN_8000343c(unaff_s8 + 0x75cc,unaff_s7 + -0x2f00,0x3d);
      }
      param_1 = (undefined4 *)0x0;
      if (unaff_s0 == (undefined4 *)0xfffffffc) {
        if (_DAT_00000014 != 0) {
          _DAT_00000014 = 0;
          if (iRam000000c0 != 0) {
            iRam000000c0 = 0;
          }
          goto LAB_8013ffa4;
        }
        in_v1 = iRam000000c4;
      }
      else {
        in_v1 = unaff_s0[0x32];
      }
    }
    unaff_s5 = 1;
    unaff_s2 = unaff_s0;
    if (in_v1 != 0) goto code_r0x8013ffb8;
    if ((int)unaff_s4 < 4) {
      *(undefined4 *)((int)unaff_s4 * 8 + in_stack_00000020) = 0;
      uVar2 = FUN_8013fec4();
      return uVar2;
    }
    iVar1 = unaff_s0[0x32];
  } while( true );
}


/* ===== TARGET 0x80140054 =====
Function: FUN_80140054 @ 80140054
Direct callers:
  FUN_8013faf0 @ 8013faf0
*/

/* WARNING: Removing unreachable block (ram,0x8014000c) */
/* WARNING: Removing unreachable block (ram,0x8013ff7c) */
/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

undefined4 FUN_80140054(undefined4 *param_1,int param_2)

{
  undefined4 uVar1;
  int iVar2;
  undefined4 *unaff_s0;
  undefined4 *unaff_s1;
  int unaff_s3;
  undefined4 *unaff_s4;
  int unaff_s6;
  int unaff_s7;
  int unaff_s8;
  undefined4 uStack00000070;
  undefined4 uStack00000074;
  undefined4 *puStack00000078;
  int in_stack_00000080;
  
LAB_80140058:
  uStack00000070 = *(undefined4 *)(param_2 + 0x10);
  *(undefined4 *)(unaff_s3 + 0x2d5c) = uStack00000070;
  do {
    unaff_s4 = (undefined4 *)((int)unaff_s4 + 1);
    uStack00000074 = param_1[1];
    puStack00000078 = (undefined4 *)param_1[2];
    *unaff_s1 = uStack00000070;
    unaff_s1[1] = puStack00000078;
    unaff_s1 = unaff_s1 + 2;
    param_1 = puStack00000078;
    if ((int)unaff_s0[0x32] < 1) {
LAB_8013ffa4:
      iVar2 = unaff_s0[0x32];
    }
    else {
      iVar2 = *(int *)(unaff_s3 + 0x2d5c);
      unaff_s0[0x32] = unaff_s0[0x32] + -1;
      if (iVar2 != 0) {
        uVar1 = *(undefined4 *)(iVar2 + 0x10);
        *(undefined4 *)(unaff_s3 + 0x2d5c) = uVar1;
        return uVar1;
      }
      if (unaff_s6 != 0) {
                    /* WARNING: Subroutine does not return */
        FUN_8000343c(unaff_s8 + 0x75cc,unaff_s7 + -0x2f00,0x3d);
      }
      param_1 = (undefined4 *)0x0;
      if (unaff_s0 == (undefined4 *)0xfffffffc) {
        if (_DAT_00000014 != 0) {
          _DAT_00000014 = 0;
          if (iRam000000c0 != 0) {
            iRam000000c0 = 0;
          }
          goto LAB_8013ffa4;
        }
        iVar2 = iRam000000c4;
      }
      else {
        iVar2 = unaff_s0[0x32];
      }
    }
    if (iVar2 == 0) {
      if ((int)unaff_s4 < 4) {
        *(undefined4 *)((int)unaff_s4 * 8 + in_stack_00000080) = 0;
        uVar1 = FUN_8013fec4();
        return uVar1;
      }
      iVar2 = unaff_s0[0x32];
      goto LAB_8013ffc8;
    }
    if (3 < (int)unaff_s4) break;
    param_1 = (undefined4 *)(unaff_s3 + 0x2d60);
    if (iVar2 != 0) {
      if (*(int *)(unaff_s3 + 0x2d5c) == 0) {
        if (unaff_s6 != 0) {
                    /* WARNING: Subroutine does not return */
          FUN_8000343c(unaff_s8 + 0x75cc,unaff_s7 + -0x2f00,0x46);
        }
        param_1 = (undefined4 *)*unaff_s0;
      }
      else {
        param_1 = (undefined4 *)*unaff_s0;
      }
    }
    uStack00000070 = *param_1;
  } while( true );
  iVar2 = unaff_s0[0x32];
LAB_8013ffc8:
  unaff_s4 = &DAT_80200000;
  if (iVar2 == 0) {
    return 1;
  }
  unaff_s1 = &DAT_802075c4;
  while (iVar2 < 1) {
    iVar2 = unaff_s0[0x32];
    if (iVar2 == 0) {
      return 1;
    }
  }
  param_2 = *(int *)(unaff_s3 + 0x2d5c);
  unaff_s0[0x32] = iVar2 + -1;
  if (param_2 == 0) {
                    /* WARNING: Subroutine does not return */
    FUN_8000343c(&DAT_802075cc,&DAT_801ed100);
  }
  goto LAB_80140058;
}


/* ===== TARGET 0x80142370 =====
Function: FUN_80142370 @ 80142370
Direct callers:
  FUN_8013fa6c @ 8013fa6c
*/

void FUN_80142370(undefined4 param_1,undefined4 param_2,undefined1 param_3,int param_4)

{
  int iVar1;
  int *in_t0;
  undefined4 in_t1;
  
  *(undefined1 *)(param_4 + 9) = param_3;
  iVar1 = *in_t0;
  *(undefined4 *)(iVar1 + 0x7c4) = param_2;
  *(undefined4 *)(iVar1 + 0x7c0) = in_t1;
  return;
}


/* ===== TARGET 0x80142620 =====
Function: FUN_80142620 @ 80142620
Direct callers:
  FUN_8013fa6c @ 8013fa6c
*/

void FUN_80142620(int param_1,int param_2,uint param_3,int param_4)

{
  int iVar1;
  int iVar2;
  undefined4 in_t0;
  int in_t1;
  undefined4 in_t2;
  uint in_t3;
  uint in_t4;
  undefined4 in_t5;
  int iVar3;
  int in_t7;
  int unaff_s0;
  undefined4 unaff_s1;
  undefined4 unaff_s2;
  int unaff_s3;
  uint unaff_s4;
  uint unaff_s5;
  uint in_t8;
  
  *(undefined4 *)(param_1 + 0x30) = unaff_s1;
  iVar3 = 2;
  *(undefined4 *)(param_1 + 0x20) = unaff_s2;
  *(undefined4 *)(param_1 + 0x2c) = in_t2;
  *(undefined4 *)(param_1 + 0x1c) = unaff_s1;
  *(undefined4 *)(param_1 + 0x24) = unaff_s1;
  *(undefined4 *)(param_1 + 0x28) = in_t2;
  *(int *)(param_1 + 0x34) = in_t1;
  *(uint *)(param_4 + 4) =
       *(uint *)(param_4 + 4) & 0xf | (param_3 & 0x1f) << 0x13 | (param_3 & 0x1f) << 0xe |
       (param_3 & 0x1f) << 9 | (in_t3 & 0x1f) << 4 | in_t1 << 0x1c | (in_t4 & 0xf) << 0x18;
  *(undefined4 *)(param_4 + 0xc) = in_t0;
  *(undefined4 *)(param_4 + 8) = in_t5;
  *(undefined4 *)(param_2 + 0xc) = in_t0;
  *(uint *)(param_2 + 4) =
       *(uint *)(param_2 + 4) & 0xf | (param_3 & 0x1f) << 0x13 | (param_3 & 0x1f) << 0xe |
       (param_3 & 0x1f) << 9 | (in_t3 & 0x1f) << 4 | in_t1 << 0x1c | (in_t4 & 0xf) << 0x18;
  *(undefined4 *)(param_2 + 8) = in_t5;
  iVar1 = *(int *)(unaff_s3 + 0x2d14);
  iVar2 = in_t7;
  do {
    iVar3 = iVar3 + -1;
    *(uint *)(iVar2 + 0x38) =
         ((*(uint *)(iVar2 + 0x38) | unaff_s5) & 0x9fffffff | (uint)(iVar1 == 0) << 0x1d | unaff_s4)
         & 0xf07fffff | (in_t8 & 0x1f) << 0x17 | 0x200000;
    iVar2 = iVar2 + 0xc;
  } while (-1 < iVar3);
  *(uint *)(in_t7 + 0x68) = *(uint *)(in_t7 + 0x68) & 0x8081ffff | (in_t8 & 0x7f) << 0x18 | 0x20000;
  *(uint *)(in_t7 + 0x5c) = *(uint *)(in_t7 + 0x5c) | 0x8000;
  *(char *)(unaff_s0 + 0x77d) = (char)in_t8;
  *(char *)(unaff_s0 + 0x76d) = (char)in_t8;
  return;
}


