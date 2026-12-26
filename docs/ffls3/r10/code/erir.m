function [s,w,kept] = erir(A,B,r)
% Signed residual repair, lexicographic (w,abs(s),s). MATLAB double arithmetic.
% Reference O(n^2 log n) prefix sort, not the Python rational heap implementation.
A=A(:);B=B(:);n=numel(A);m=n-r;
assert(n==numel(B)&&all(isfinite(A))&&all(isfinite(B))&&r==floor(r)&&m>=1&&m<=n);
[A,k]=sort(A);B=B(k);best=[Inf Inf Inf];
for j=m:n
  h=sort(B(1:j),'descend');z=h(m);
  ww=max(0,(A(j)-z)/2);ss=min(max(0,A(j)-ww),z+ww);
  cand=[ww abs(ss) ss];
  q=find(cand~=best,1);
  if ~isempty(q)&&cand(q)<best(q),best=cand;end
end
w=best(1);s=best(3);kept=sum(A-w<=s & s<=B+w);
end
