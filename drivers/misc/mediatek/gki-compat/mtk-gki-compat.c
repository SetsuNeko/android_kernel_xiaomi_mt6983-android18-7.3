// SPDX-License-Identifier: GPL-2.0
/*
 * MediaTek GKI compatibility shim.
 *
 * A handful of vendor drivers still call helpers that the vendor 5.10 tree
 * exported from the core but a stock GKI kernel does not export:
 *
 *   compat_alloc_user_space()   cameraisp / jpeg / ccu / vcu / vow compat ioctls
 *   dcache_clean_poc()          mediatek-drm panic scanout flush
 *   get_task_exe_file()         MobiCore executable-path hashing
 *   kernfs_get_parent()         mi_thermal_interface class lookup
 *
 * Provide them from a module instead of adding EXPORT_SYMBOL()s to the core,
 * so the kernel image keeps exactly the GKI export set and the vendor modules
 * can be loaded on an unmodified GKI kernel.  Everything used here is either
 * inline or exported by GKI itself (kernfs_get, get_file_rcu).
 */

#include <linux/module.h>
#include <linux/compat.h>
#include <linux/fs.h>
#include <linux/kernfs.h>
#include <linux/rcupdate.h>
#include <linux/sched.h>
#include <linux/sched/task.h>
#include <linux/uaccess.h>
#include <asm/barrier.h>
#include <asm/cacheflush.h>
#include <asm/ptrace.h>
#include <asm/sysreg.h>

void __user *compat_alloc_user_space(unsigned long len)
{
	void __user *ptr;

	/* If len would occupy more than half of the entire compat space... */
	if (unlikely(len > (((compat_uptr_t)~0) >> 1)))
		return NULL;

	ptr = (void __user *)user_stack_pointer(task_pt_regs(current)) - len;

	if (unlikely(!access_ok(ptr, len)))
		return NULL;

	return ptr;
}
EXPORT_SYMBOL_GPL(compat_alloc_user_space);

#ifdef MODULE
void dcache_clean_poc(unsigned long start, unsigned long end)
{
	u64 ctr = read_sysreg(ctr_el0);
	unsigned long line = 4UL << ((ctr >> 16) & 0xf);
	unsigned long addr;

	if (end <= start)
		return;

	for (addr = start & ~(line - 1); addr < end; addr += line)
		asm volatile("dc cvac, %0" : : "r" (addr) : "memory");

	dsb(sy);
	isb();
}
EXPORT_SYMBOL_GPL(dcache_clean_poc);

struct file *get_task_exe_file(struct task_struct *task)
{
	struct file *exe_file = NULL;
	struct mm_struct *mm;

	task_lock(task);
	mm = task->mm;
	if (mm && !(task->flags & PF_KTHREAD)) {
		rcu_read_lock();
		exe_file = get_file_rcu(&mm->exe_file);
		rcu_read_unlock();
	}
	task_unlock(task);

	return exe_file;
}
EXPORT_SYMBOL_GPL(get_task_exe_file);

struct kernfs_node *kernfs_get_parent(struct kernfs_node *kn)
{
	struct kernfs_node *parent;

	if (!kn)
		return NULL;

	parent = rcu_dereference(kn->__parent);
	if (parent)
		kernfs_get(parent);

	return parent;
}
EXPORT_SYMBOL_GPL(kernfs_get_parent);

#endif /* MODULE */


#include <linux/notifier.h>
#include <linux/platform_device.h>
#include <linux/remoteproc/mtk_ccu.h>

/*
 * Weak stubs for Phase-2 optional MediaTek subsystems (Modem CCCI, Camera CCU,
 * AudioDSP) that are intentionally omitted during Phase-1 bring-up. Once those
 * drivers are ported and linked in, their strong symbols automatically override
 * these stubs.
 */
int __weak exec_ccci_kern_func_by_md_id(int md_id, unsigned int id, char *buf,
					unsigned int length)
{
	return -ENODEV;
}
EXPORT_SYMBOL_GPL(exec_ccci_kern_func_by_md_id);

/*
 * The audio stack (sound/soc/mediatek/common/mtk-afe-external.c) and the
 * AudioDSP driver (drivers/misc/mediatek/adsp/adsp_feature_table.c) provide
 * strong definitions of these helpers once enabled; the weak stubs must then
 * be compiled out or modpost reports duplicate exports.
 */
#if !IS_ENABLED(CONFIG_SND_SOC_MEDIATEK)
int __weak register_3way_semaphore_notifier(struct notifier_block *nb)
{
	return 0;
}
EXPORT_SYMBOL_GPL(register_3way_semaphore_notifier);

int __weak unregister_3way_semaphore_notifier(struct notifier_block *nb)
{
	return 0;
}
EXPORT_SYMBOL_GPL(unregister_3way_semaphore_notifier);
#endif

#if !IS_ENABLED(CONFIG_MTK_AUDIODSP_SUPPORT)
bool __weak is_adsp_feature_in_active(void)
{
	return false;
}
EXPORT_SYMBOL_GPL(is_adsp_feature_in_active);
#endif

/*
 * CCU weak stubs: only needed when the camera/CCU remoteproc stack is not
 * built in (e.g. audio-only debug builds).  When CONFIG_MTK_CCU_RPROC is
 * enabled the strong definitions in drivers/remoteproc/mtk_ccu_ipi.c are
 * linked instead; keeping both exported would make modpost complain about
 * duplicate exports.
 */
#if !IS_ENABLED(CONFIG_MTK_CCU_RPROC)
int __weak mtk_ccu_rproc_ipc_send(struct platform_device *pdev,
				  enum mtk_ccu_feature_type feature,
				  uint32_t msg_id, void *buf, uint32_t len)
{
	return -ENODEV;
}
EXPORT_SYMBOL_GPL(mtk_ccu_rproc_ipc_send);

int __weak mtk_ccu_ipc_register(struct platform_device *pdev,
				enum mtk_ccu_to_ap_msg_id msg_id,
				mtk_ccu_ipc_handle_t handle, void *priv)
{
	return -ENODEV;
}
EXPORT_SYMBOL_GPL(mtk_ccu_ipc_register);

int __weak mtk_ccu_rproc_get_inforeg(struct platform_device *pdev,
				     uint32_t regno, uint32_t *data)
{
	if (data)
		*data = 0;
	return -ENODEV;
}
EXPORT_SYMBOL_GPL(mtk_ccu_rproc_get_inforeg);
#endif

MODULE_DESCRIPTION("MediaTek GKI compatibility shim");
MODULE_LICENSE("GPL");
