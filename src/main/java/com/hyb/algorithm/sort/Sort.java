package com.hyb.algorithm.sort;

import java.util.ArrayList;
import java.util.List;

/**
 * @author hongyubin
 * @description:
 * @Copyright: 厦门神州鹰掌通家园项目组
 * @date 2023/7/22
 **/
public class Sort {
	public static void main(String[] args) {
		int[] arr = {1, 3, 2,4};
		//选择
//		int[] ints = selectSort(arr);
		//-----
//		int[] ints = new int[arr.length] ;
//		mergeSort(arr,0,arr.length-1, ints);

		quickSort(arr,0,arr.length-1);
		int[] ints = arr;
		for (int i = 0; i < ints.length; i++) {
			System.out.print(ints[i]);
		}
	}
//-------------------------------------------------------------------------

	/**
	 * 插入排序思想 将未排序区的数据放入已排序区的合适位置
	 *  已排序区数据跟未排序第一个比较，然后后移 然后将未排序插入对应位置
	 * 3    2 1
	 * 2 3    1
	 * 1 2 3
	 * @param arr
	 * @return
	 */
	private static int[] insertSort(int[] arr) {
		if(arr.length <= 1){
			return arr;
		}
		int n = arr.length ;
		for (int i = 1 ; i < n ; i++) {
			int value = arr[i];
			int j = i-1;
			for (; j >=0 ; j--) {
				//如果当前数小于排序区当前数，数据向前移动一位
				if(value<arr[j]){
					arr[j+1] = arr[j];
				}else {
					break;
				}
			}
			//插入
			arr[j+1] = value;
		}
		return arr;
	}
//-------------------------------------------------------------------------

	/**
	 * 冒泡排序
	 * @param arr
	 * @return
	 */
	public static int[] bubblingSort(int[] arr){
		if(arr.length<= 1){
			return arr;
		}
		int n = arr.length;
		for (int i = 0; i < n-1; i++) {
			for (int j = i+1; j < n ; j++) {
				if(arr[i]>arr[j]){
					int temp = arr[i];
					arr[i] = arr[j];
					arr[j] = temp;
				}
			}

		}
		return arr;
	}
//-------------------------------------------------------------------------

	/**
	 * 选择排序 选择未排序区中最小数据放到左边
	 * @return
	 */
	public static int[] selectSort(int[] arr){
		if(arr.length<= 1){
			return arr;
		}
		int n = arr.length;
		for (int i = 0; i < n-1; i++) {
			for (int j = i+1; j < n ; j++) {
				if(arr[i] > arr[j]){
					int temp = arr[i];
					arr[i] = arr[j];
					arr[j] = temp;
				}
			}
		}
		return arr;

	}
//-------------------------------------------------------------------------

	/**
	 * 归并
	 * 分治
	 *
	 * @param arr
	 * @param left
	 * @param right
	 * @param temp
	 */
	public static void mergeSort(int[] arr, int left ,int right,int[] temp){
		if(left>=right ){
			return;
		}
		//分区中间数
		int middle =(right-left)/2+left;
		//分
		mergeSort(arr,left,middle,temp);
		mergeSort(arr,middle+1,right,temp);
		//合
		merge(arr,left,middle,right,temp);
	}

	/**
	 * 两数组合并
	 * @param arr
	 * @param left
	 * @param right
	 * @param temp
	 */
	private static void  merge(int[] arr, int left,int mid ,int right,int[] temp){
		int index = left;
		int leftIndex = left;
		int rightIndex = mid +1;
		while(index <= right){
			if(leftIndex>mid){
				temp[index] = arr[rightIndex];
				rightIndex++;
			} else if (mid>right){
				temp[index] = arr[leftIndex];
				leftIndex++;
			}else if(arr[leftIndex]<= arr[rightIndex]){
				temp[index] = arr[leftIndex];
				leftIndex++;
			}else{
				temp[index] = arr[rightIndex];
				rightIndex++;
			}
			index++;
		}
	}

//-------------------------------------------------------------------------


	/**
	 * 分区
	 *
	 * @param arrs
	 * @param start
	 * @param end
	 */
	public static int partition(int[] arrs,int start ,int end){
		int p = arrs[end];
		int index =start;
		int leftIndex = start;
		//leftIndex左边为已处理的区间，当index指向的数据小于目标数据，交换数据，实现移动
		for (;index<end;index++){
			if(arrs[index]<p){
				swap(arrs, leftIndex, index);
				leftIndex++;//交换完已处理区间指针移动一位
			}
		}
		swap(arrs, leftIndex, end);
		return leftIndex;
	}

	public static void swap(int[] arrs,int i,int j){
		int temp = arrs[i];
		arrs[i] = arrs[j];
		arrs[j] = temp;
	}

	public static void quickSort(int[] arrs,int start ,int end){
		if(start>=end){
			return;
		}

		int partition = partition2(arrs, start, end);
		quickSort(arrs, start, partition-1);
		quickSort(arrs, partition+1, end);
	}
	public static int partition2(int[] arrs,int start ,int end){
		List<Integer> left = new ArrayList<>();
		List<Integer> right = new ArrayList<>();
		int p = arrs[end];
		for (int i = start; i < end; i++) {
			int arr = arrs[i];
			if(arr<p){
				left.add(arr);
			}else{
				right.add(arr);
			}
		}
		for (int i = 0; i < left.size(); i++) {
			arrs[start+i] = left.get(i);
		}
		arrs[start+left.size()] = p;
		for (int i = 0; i < right.size(); i++) {
			arrs[start+left.size()+i+1] = right.get(i);
		}
		return start+left.size();
	}
	//桶排序，数据量
}
