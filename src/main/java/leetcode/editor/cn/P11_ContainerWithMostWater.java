//给定一个长度为 n 的整数数组 height 。有 n 条垂线，第 i 条线的两个端点是 (i, 0) 和 (i, height[i]) 。 
//
// 找出其中的两条线，使得它们与 x 轴共同构成的容器可以容纳最多的水。 
//
// 返回容器可以储存的最大水量。 
//
// 说明：你不能倾斜容器。 
//
// 
//
// 示例 1： 
//
// 
//
// 
//输入：[1,8,6,2,5,4,8,3,7]
//输出：49 
//解释：图中垂直线代表输入数组 [1,8,6,2,5,4,8,3,7]。在此情况下，容器能够容纳水（表示为蓝色部分）的最大值为 49。 
//
// 示例 2： 
//
// 
//输入：height = [1,1]
//输出：1
// 
//
// 
//
// 提示： 
//
// 
// n == height.length 
// 2 <= n <= 10⁵ 
// 0 <= height[i] <= 10⁴ 
// 
// Related Topics 贪心 数组 双指针 👍 3474 👎 0


package leetcode.editor.cn;

/**
 * 盛最多水的容器
 * @author hongyubin
 * @date 2022-05-06 22:09:18
 */
public class P11_ContainerWithMostWater{
	 public static void main(String[] args) {
	 	 //测试代码
	 	 Solution solution = new P11_ContainerWithMostWater().new Solution();
	 }
	 
//力扣代码
//leetcode submit region begin(Prohibit modification and deletion)
class Solution {
	 	//方式一两重循环遍历
//    public int maxArea(int[] height) {
//		int max = 0;
//		for (int i = 0; i < height.length - 1; i++) {
//			for (int j = i+1; j < height.length; j++) {
//				int area = (j-i)*Math.min(height[i],height[j]);
//				max = max>area?max:area;
//			}
//		}
//		return max;
//    }
    //方式二 双指针
	public int maxArea(int[] height) {

		int max = Integer.MIN_VALUE;
		int i = 0;
		int j = height.length-1;
		int area = 0;
		while (i<j){
			area = (j-i)*Math.min(height[i],height[j]);
			max = max>area?max:area;
			if(height[i]>height[j]){
				j--;
			}else{
				i++;
			}
		}
		return max;
	}

}
//leetcode submit region end(Prohibit modification and deletion)

}
