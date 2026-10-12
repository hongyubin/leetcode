//在经典汉诺塔问题中，有 3 根柱子及 N 个不同大小的穿孔圆盘，盘子可以滑入任意一根柱子。一开始，所有盘子自上而下按升序依次套在第一根柱子上(即每一个盘子只
//能放在更大的盘子上面)。移动圆盘时受到以下限制: (1) 每次只能移动一个盘子; (2) 盘子只能从柱子顶端滑出移到下一根柱子; (3) 盘子只能叠在比它大的盘
//子上。 
//
// 请编写程序，用栈将所有盘子从第一根柱子移到最后一根柱子。 
//
// 你需要原地修改栈。 
//
// 示例 1： 
//
// 
// 输入：A = [2, 1, 0], B = [], C = []
// 输出：C = [2, 1, 0]
// 
//
// 示例 2： 
//
// 
// 输入：A = [1, 0], B = [], C = []
// 输出：C = [1, 0]
// 
//
// 提示： 
//
// 
// A 中盘子的数目不大于 14 个。 
// 
//
// Related Topics 递归 数组 👍 286 👎 0


package leetcode.editor.cn;

import java.util.List;

/**
 * 汉诺塔问题
 *
 * @author hongyubin
 * @date 2025-05-14 13:49:34
 */
public class HanotaLcci {
	public static void main(String[] args) {
		//测试代码
		Solution solution = new HanotaLcci().new Solution();
	}

	//力扣代码
//leetcode submit region begin(Prohibit modification and deletion)
	class Solution {


		//移动
		public void move(List<Integer> src,List<Integer> target){
			//顶部取数
			Integer top = src.remove(src.size() - 1);
			target.add(top);

		}
		public void dfs(int i ,List<Integer> src, List<Integer> buf, List<Integer> target){
			if (i ==1) {
				move(src,target);
				return;
			}
			//将i-1块进行整体平移
			dfs(i-1,src,target,buf);
			move(src,target);
			dfs(i-1,buf,src,target);


		}

		public void hanota(List<Integer> src, List<Integer> buf, List<Integer> target) {
			dfs(src.size(),src,buf,target);

		}
	}
//leetcode submit region end(Prohibit modification and deletion)

}
